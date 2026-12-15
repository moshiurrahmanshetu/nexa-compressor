"""Phase 03 tests — FileScanner validation, metadata and duplicates.

All fixtures are synthetic byte strings with real file signatures; no
external files or downloads are used.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from app.models.file_info import FileCategory, ValidationStatus
from app.services.file_scanner import FileScanner
from app.utils.formatting import human_readable_size

# Minimal but signature-correct file contents.
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 60
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40 + b"IEND"
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 40
AVIF = b"\x00\x00\x00\x20ftypavif\x00\x00\x00\x00avif" + b"\x00" * 40
PDF = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


@pytest.fixture()
def scanner():
    return FileScanner()


def make_file(tmp_path, name: str, content: bytes):
    p = tmp_path / name
    p.write_bytes(content)
    return p


# ---------------------------------------------------------------------------
# Supported formats
# ---------------------------------------------------------------------------
class TestSupportedFiles:
    @pytest.mark.parametrize(
        "ext,content,fmt",
        [
            (".jpg", JPEG, "JPEG"),
            (".jpeg", JPEG, "JPEG"),
            (".png", PNG, "PNG"),
            (".webp", WEBP, "WebP"),
            (".avif", AVIF, "AVIF"),
            (".pdf", PDF, "PDF"),
        ],
    )
    def test_valid_signature(self, scanner, tmp_path, ext, content, fmt):
        f = make_file(tmp_path, f"sample{ext}", content)
        r = scanner.scan_file(f)
        assert r.status == ValidationStatus.VALID
        assert r.is_valid
        assert r.detected_format == fmt
        assert r.size_bytes == len(content)
        assert r.size_human == human_readable_size(len(content))
        assert r.file_name == f.name
        assert r.message == ""

    def test_category_image(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.png", PNG)
        assert scanner.scan_file(f).category == FileCategory.IMAGE

    def test_category_pdf(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.pdf", PDF)
        assert scanner.scan_file(f).category == FileCategory.PDF

    def test_uppercase_extension(self, scanner, tmp_path):
        f = make_file(tmp_path, "PHOTO.JPG", JPEG)
        r = scanner.scan_file(f)
        assert r.status == ValidationStatus.VALID
        assert r.extension == "jpg"

    def test_mixed_case_extension(self, scanner, tmp_path):
        f = make_file(tmp_path, "doc.PdF", PDF)
        assert scanner.scan_file(f).status == ValidationStatus.VALID


# ---------------------------------------------------------------------------
# Invalid files
# ---------------------------------------------------------------------------
class TestInvalidFiles:
    def test_unsupported_extension(self, scanner, tmp_path):
        f = make_file(tmp_path, "notes.txt", b"hello")
        r = scanner.scan_file(f)
        assert r.status == ValidationStatus.UNSUPPORTED
        assert ".txt" in r.message

    def test_no_extension(self, scanner, tmp_path):
        f = make_file(tmp_path, "README", b"hello")
        assert scanner.scan_file(f).status == ValidationStatus.UNSUPPORTED

    def test_extension_content_mismatch(self, scanner, tmp_path):
        # PNG bytes wearing a .jpg extension.
        f = make_file(tmp_path, "fake.jpg", PNG)
        r = scanner.scan_file(f)
        assert r.status == ValidationStatus.INVALID_FORMAT
        assert "JPEG" in r.message

    def test_random_bytes_with_image_ext(self, scanner, tmp_path):
        f = make_file(tmp_path, "bad.png", os.urandom(256))
        r = scanner.scan_file(f)
        # Random bytes could theoretically match; overwhelmingly unlikely.
        assert r.status in (
            ValidationStatus.INVALID_FORMAT,
            ValidationStatus.VALID,
        )
        if r.status == ValidationStatus.VALID:
            pytest.skip("random bytes accidentally matched PNG signature")

    def test_empty_file(self, scanner, tmp_path):
        f = make_file(tmp_path, "empty.jpg", b"")
        r = scanner.scan_file(f)
        assert r.status == ValidationStatus.EMPTY
        assert r.size_bytes == 0

    def test_missing_file(self, scanner, tmp_path):
        r = scanner.scan_file(tmp_path / "does_not_exist.jpg")
        assert r.status == ValidationStatus.MISSING
        assert r.size_bytes == 0

    def test_directory_rejected(self, scanner, tmp_path):
        r = scanner.scan_file(tmp_path)
        assert r.status == ValidationStatus.UNSUPPORTED
        assert "directory" in r.message.lower()

    def test_unreadable_file(self, scanner, tmp_path):
        f = make_file(tmp_path, "locked.jpg", JPEG)
        os.chmod(f, stat.S_IREAD)  # read-only; Windows may still allow read
        try:
            r = scanner.scan_file(f)
        finally:
            os.chmod(f, stat.S_IREAD | stat.S_IWRITE)
        # On Windows chmod rarely blocks reads; accept either outcome but
        # the scan must never raise.
        assert r.status in (ValidationStatus.VALID, ValidationStatus.UNREADABLE)

    def test_scan_never_raises_on_garbage_path(self, scanner):
        r = scanner.scan_file("")
        assert r.status in (
            ValidationStatus.MISSING,
            ValidationStatus.UNSUPPORTED,
        )


# ---------------------------------------------------------------------------
# Category filtering
# ---------------------------------------------------------------------------
class TestCategoryFilter:
    def test_pdf_rejected_on_image_page(self, scanner, tmp_path):
        f = make_file(tmp_path, "doc.pdf", PDF)
        r = scanner.scan_file(f, categories={FileCategory.IMAGE})
        assert r.status == ValidationStatus.UNSUPPORTED
        assert "PDF" in r.message

    def test_image_rejected_on_pdf_page(self, scanner, tmp_path):
        f = make_file(tmp_path, "pic.png", PNG)
        r = scanner.scan_file(f, categories={FileCategory.PDF})
        assert r.status == ValidationStatus.UNSUPPORTED

    def test_matching_category_accepted(self, scanner, tmp_path):
        f = make_file(tmp_path, "pic.png", PNG)
        r = scanner.scan_file(f, categories={FileCategory.IMAGE})
        assert r.status == ValidationStatus.VALID


# ---------------------------------------------------------------------------
# Path handling
# ---------------------------------------------------------------------------
class TestPathHandling:
    def test_spaces_in_filename(self, scanner, tmp_path):
        f = make_file(tmp_path, "my holiday photo 2024.png", PNG)
        assert scanner.scan_file(f).status == ValidationStatus.VALID

    def test_bangla_filename(self, scanner, tmp_path):
        f = make_file(tmp_path, "ছবি ফাইল.png", PNG)
        r = scanner.scan_file(f)
        assert r.status == ValidationStatus.VALID
        assert r.file_name == "ছবি ফাইল.png"

    def test_unicode_filename(self, scanner, tmp_path):
        f = make_file(tmp_path, "café—final.webp", WEBP)
        assert scanner.scan_file(f).status == ValidationStatus.VALID

    def test_str_path_accepted(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.jpg", JPEG)
        assert scanner.scan_file(str(f)).status == ValidationStatus.VALID

    def test_nested_directories(self, scanner, tmp_path):
        deep = tmp_path / "a" / "b" / "c"
        deep.mkdir(parents=True)
        f = deep / "deep.jpg"
        f.write_bytes(JPEG)
        assert scanner.scan_file(f).status == ValidationStatus.VALID


# ---------------------------------------------------------------------------
# Duplicate detection
# ---------------------------------------------------------------------------
class TestDuplicates:
    def test_same_path_twice(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.png", PNG)
        results = scanner.scan_files([f, f])
        assert results[0].status == ValidationStatus.VALID
        assert results[1].status == ValidationStatus.DUPLICATE
        assert "Duplicate" in results[1].message

    def test_case_variant_path_is_duplicate(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.png", PNG)
        variant = Path(str(f).upper())
        results = scanner.scan_files([f, variant])
        assert results[0].status == ValidationStatus.VALID
        assert results[1].status == ValidationStatus.DUPLICATE

    def test_dot_segment_normalization(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.png", PNG)
        variant = tmp_path / "sub" / ".." / "a.png"
        results = scanner.scan_files([f, variant])
        assert results[1].status == ValidationStatus.DUPLICATE

    def test_same_name_different_dirs_not_duplicate(self, scanner, tmp_path):
        d1 = tmp_path / "one"
        d2 = tmp_path / "two"
        d1.mkdir()
        d2.mkdir()
        f1 = make_file(d1, "same.png", PNG)
        f2 = make_file(d2, "same.png", PNG + b"extra")
        results = scanner.scan_files([f1, f2])
        assert all(r.status == ValidationStatus.VALID for r in results)

    def test_first_occurrence_not_removed(self, scanner, tmp_path):
        f = make_file(tmp_path, "a.png", PNG)
        results = scanner.scan_files([f, f, f])
        assert results[0].is_valid
        assert results[1].status == ValidationStatus.DUPLICATE
        assert results[2].status == ValidationStatus.DUPLICATE


# ---------------------------------------------------------------------------
# Batch scanning & metadata
# ---------------------------------------------------------------------------
class TestBatchAndMetadata:
    def test_mixed_batch(self, scanner, tmp_path):
        files = [
            make_file(tmp_path, "a.jpg", JPEG),
            make_file(tmp_path, "b.txt", b"nope"),
            make_file(tmp_path, "c.pdf", PDF),
            tmp_path / "missing.png",
        ]
        results = scanner.scan_files(files)
        assert [r.status for r in results] == [
            ValidationStatus.VALID,
            ValidationStatus.UNSUPPORTED,
            ValidationStatus.VALID,
            ValidationStatus.MISSING,
        ]

    def test_metadata_fields(self, scanner, tmp_path):
        f = make_file(tmp_path, "photo.png", PNG)
        r = scanner.scan_file(f)
        assert r.path == f
        assert r.file_name == "photo.png"
        assert r.extension == "png"
        assert r.detected_format == "PNG"
        assert r.category == FileCategory.IMAGE
        assert r.size_bytes > 0
        assert r.size_human.endswith("B")

    def test_one_bad_file_does_not_crash_batch(self, scanner, tmp_path):
        good = make_file(tmp_path, "good.jpg", JPEG)
        bad = make_file(tmp_path, "bad.jpg", b"garbage")
        results = scanner.scan_files([bad, good])
        assert results[0].status == ValidationStatus.INVALID_FORMAT
        assert results[1].status == ValidationStatus.VALID


# ---------------------------------------------------------------------------
# Formatting helper
# ---------------------------------------------------------------------------
class TestHumanReadableSize:
    @pytest.mark.parametrize(
        "size,expected",
        [
            (0, "0 B"),
            (512, "512 B"),
            (1024, "1.0 KB"),
            (1536, "1.5 KB"),
            (1024 * 1024, "1.0 MB"),
            (5 * 1024 * 1024, "5.0 MB"),
        ],
    )
    def test_sizes(self, size, expected):
        assert human_readable_size(size) == expected
