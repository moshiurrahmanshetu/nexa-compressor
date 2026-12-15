"""Embedded-image optimization for PDFs (pikepdf + Pillow, Qt-free).

Strategy: walk page /XObject images, and for JPEG (DCTDecode) and
JPEG2000 (JPXDecode) streams decode with Pillow and re-encode at a
target quality, writing the new bytes back into the same image object.
Dict keys (Width/Height/BitsPerComponent/ColorSpace) are preserved, so
placement, layout, masks and page content are untouched. Images that
cannot be safely decoded/re-encoded, or whose re-encode is not smaller,
are skipped and counted — never corrupted.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import pikepdf
from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # PDFs legitimately hold large images


@dataclass
class ImageOptStats:
    optimized: int = 0
    skipped: int = 0
    bytes_before: int = 0
    bytes_after: int = 0
    notes: list[str] = field(default_factory=list)


# Filters we can safely decode+re-encode through Pillow.
_SUPPORTED = {"/DCTDecode", "/JPXDecode"}


def _jpeg_bytes(img: Image.Image, quality: int, has_alpha: bool) -> bytes:
    buf = io.BytesIO()
    if has_alpha:
        # JPEG has no alpha — flatten onto white (masks are separate
        # PDF objects and remain untouched).
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img.convert("RGBA"), mask=img.convert("RGBA").getchannel("A"))
        img = bg
    elif img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.save(buf, "JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def _extract_codestream(obj) -> bytes | None:
    """Return the JPEG/JPX codestream bytes for an image XObject.

    ``read_bytes()`` fails on streams qpdf can't fully decode (e.g.
    ASCII85+DCT); fall back to raw bytes and peel the outer filters
    ourselves (ASCII85, Flate). DCT/JPX data is passed through.
    """
    import base64
    import zlib

    filters = obj.get("/Filter")
    flist = (
        [str(f) for f in filters]
        if isinstance(filters, pikepdf.Array)
        else ([str(filters)] if filters is not None else [])
    )
    try:
        return obj.read_bytes()
    except Exception:
        pass
    try:
        data = obj.read_raw_bytes()
    except Exception:
        return None
    for f in flist:
        if f == "/ASCII85Decode":
            data = base64.a85decode(data.strip(), adobe=True)
        elif f == "/FlateDecode":
            data = zlib.decompress(data)
        elif f in ("/DCTDecode", "/JPXDecode", "/CCITTFaxDecode"):
            break  # codestream — stop peeling
        elif f in ("/LZWDecode", "/RunLengthDecode", "/ASCIIHexDecode"):
            return None  # unsupported outer filter
    return data


def _image_filter(obj: pikepdf.Object) -> str | None:
    f = obj.get("/Filter")
    if f is None:
        return None
    if isinstance(f, pikepdf.Array):
        # e.g. [/ASCII85Decode /DCTDecode] — take the last (real) filter
        f = f[-1]
    return str(f)


def optimize_pdf_images(
    pdf: pikepdf.Pdf,
    quality: int = 80,
    stats: ImageOptStats | None = None,
) -> ImageOptStats:
    """Recompress eligible embedded images in ``pdf`` in place.

    Returns stats; the caller still owns saving the PDF.
    """
    stats = stats or ImageOptStats()
    seen: set[int] = set()  # dedupe shared image XObjects

    for page in pdf.pages:
        resources = page.get("/Resources")
        if resources is None:
            continue
        xobjects = resources.get("/XObject")
        if xobjects is None:
            continue
        for _, xobj in xobjects.items():
            try:
                if xobj.get("/Subtype") != "/Image":
                    continue
                key = id(xobj.objgen) if hasattr(xobj, "objgen") else id(xobj)
                if key in seen:
                    continue
                seen.add(key)
                _optimize_one(xobj, quality, stats)
            except Exception as exc:  # noqa: BLE001
                stats.skipped += 1
                stats.notes.append(f"image skipped: {exc}")
    return stats


def _optimize_one(obj, quality: int, stats: ImageOptStats) -> None:
    filt = _image_filter(obj)
    if filt not in _SUPPORTED:
        stats.skipped += 1
        stats.notes.append(f"unsupported filter {filt}")
        return

    raw = _extract_codestream(obj)
    if raw is None:
        stats.skipped += 1
        stats.notes.append("could not extract image stream")
        return
    stats.bytes_before += len(raw)
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            has_alpha = "A" in im.getbands() or (
                im.mode == "P" and "transparency" in im.info
            )
            new = _jpeg_bytes(im, quality, has_alpha)
    except Exception as exc:  # noqa: BLE001
        stats.skipped += 1
        stats.notes.append(f"decode failed: {exc}")
        return

    stats.bytes_after += len(new)
    if len(new) >= len(raw):
        stats.skipped += 1
        return  # keep original — never grow an image

    # Replace stream bytes, keep DCTDecode filter + all dict keys.
    obj.write(new, filter=pikepdf.Name.DCTDecode)
    stats.optimized += 1
