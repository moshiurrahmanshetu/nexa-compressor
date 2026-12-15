"""Phase 06 tests — folder scanning, batch processing, job management."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

from app.models.batch import FileJob, JobStatus  # noqa: E402
from app.services.batch_processor import BatchProcessor  # noqa: E402
from app.services.folder_scanner import FolderScanner  # noqa: E402
from app.engines.image_engine import ImageCompressionSettings  # noqa: E402


def img(path: Path, fmt="JPEG", size=(40, 30)):
    Image.new("RGB", size, (50, 120, 200)).save(path, fmt)
    return path


@pytest.fixture()
def folder_tree(tmp_path):
    root = tmp_path / "photos"
    (root / "event" / "sub").mkdir(parents=True)
    (root / "misc").mkdir()
    img(root / "a.jpg")
    img(root / "b.png", "PNG")
    img(root / "event" / "c.webp", "WEBP")
    img(root / "event" / "sub" / "d.avif", "AVIF")
    (root / "notes.txt").write_text("skip me")
    (root / "misc" / "e.jpg")
    img(root / "misc" / "e.jpg")
    bangla = root / "event" / "ছবি.png"
    img(bangla, "PNG")
    return root


# ---------------------------------------------------------------------------
# FolderScanner
# ---------------------------------------------------------------------------
class TestFolderScanner:
    def test_recursive_scan(self, folder_tree):
        r = FolderScanner().scan([folder_tree], recursive=True)
        names = {p.name for p in r.files}
        assert {"a.jpg", "b.png", "c.webp", "d.avif", "e.jpg", "ছবি.png"} <= names
        # Unsupported file reported as skipped.
        assert any(p.name == "notes.txt" for p, _ in r.skipped_files)

    def test_non_recursive(self, folder_tree):
        r = FolderScanner().scan([folder_tree], recursive=False)
        names = {p.name for p in r.files}
        assert "a.jpg" in names and "b.png" in names
        assert "c.webp" not in names and "d.avif" not in names

    def test_missing_folder_skipped_not_fatal(self, tmp_path):
        r = FolderScanner().scan([tmp_path / "nope"], recursive=True)
        assert r.files == []
        assert len(r.skipped_dirs) == 1

    def test_duplicate_folders_deduped(self, folder_tree):
        r = FolderScanner().scan([folder_tree, folder_tree], recursive=True)
        assert len(r.files) == len({str(p) for p in r.files})


# ---------------------------------------------------------------------------
# BatchProcessor
# ---------------------------------------------------------------------------
class TestBatchProcessor:
    def _jobs(self, *paths):
        return [FileJob(path=p) for p in paths]

    def test_all_success(self, tmp_path):
        files = [img(tmp_path / f"{n}.jpg") for n in "abc"]
        jobs = self._jobs(*files)
        s = BatchProcessor().process(jobs, ImageCompressionSettings(), tmp_path / "o")
        assert s.completed == 3 and s.failed == 0
        assert all(j.status == JobStatus.COMPLETED for j in jobs)
        assert len(list((tmp_path / "o").iterdir())) == 3

    def test_mixed_failures_continue(self, tmp_path):
        good = img(tmp_path / "good.jpg")
        bad = tmp_path / "bad.jpg"
        bad.write_bytes(b"junk")
        jobs = self._jobs(bad, good)
        s = BatchProcessor().process(jobs, ImageCompressionSettings(), tmp_path / "o")
        assert s.completed == 1 and s.failed == 1
        assert jobs[0].status == JobStatus.FAILED
        assert jobs[1].status == JobStatus.COMPLETED

    def test_cancel_marks_remaining(self, tmp_path):
        files = [img(tmp_path / f"{n}.jpg") for n in range(5)]
        jobs = self._jobs(*files)
        cancel = threading.Event()
        cancel.set()  # pre-cancelled: nothing runs
        s = BatchProcessor().process(
            jobs, ImageCompressionSettings(), tmp_path / "o", cancel_event=cancel
        )
        assert s.completed == 0
        assert all(j.status == JobStatus.CANCELLED for j in jobs)

    def test_retry_failed_only(self, tmp_path):
        good = img(tmp_path / "g.jpg")
        bad = tmp_path / "b.jpg"
        bad.write_bytes(b"junk")
        jobs = self._jobs(bad, good)
        p = BatchProcessor()
        p.process(jobs, ImageCompressionSettings(), tmp_path / "o")
        assert p.retry_failed(jobs) == 1
        assert jobs[0].status == JobStatus.PENDING
        assert jobs[1].status == JobStatus.COMPLETED  # untouched

    def test_no_duplicate_execution(self, tmp_path):
        f = img(tmp_path / "a.jpg")
        jobs = self._jobs(f)
        p = BatchProcessor()
        p.process(jobs, ImageCompressionSettings(), tmp_path / "o")
        p.process(jobs, ImageCompressionSettings(), tmp_path / "o")
        # Second run: no pending jobs -> nothing reprocessed.
        assert jobs[0].status == JobStatus.COMPLETED
        assert len(list((tmp_path / "o").iterdir())) == 1

    def test_mirror_structure(self, tmp_path):
        src_root = tmp_path / "src"
        (src_root / "sub").mkdir(parents=True)
        f = img(src_root / "sub" / "pic.jpg")
        job = FileJob(path=f, rel_parent=Path("sub"))
        BatchProcessor().process(
            [job], ImageCompressionSettings(), tmp_path / "out", mirror_structure=True
        )
        assert (tmp_path / "out" / "sub" / "pic_compressed.jpg").is_file()

    def test_flat_structure(self, tmp_path):
        f = img(tmp_path / "pic.jpg")
        job = FileJob(path=f, rel_parent=Path("sub"))
        BatchProcessor().process(
            [job], ImageCompressionSettings(), tmp_path / "out", mirror_structure=False
        )
        assert (tmp_path / "out" / "pic_compressed.jpg").is_file()
        assert not (tmp_path / "out" / "sub").exists()

    def test_originals_unchanged(self, tmp_path):
        import hashlib

        f = img(tmp_path / "a.jpg")
        before = hashlib.sha256(f.read_bytes()).hexdigest()
        BatchProcessor().process(
            self._jobs(f), ImageCompressionSettings(), tmp_path / "o"
        )
        assert hashlib.sha256(f.read_bytes()).hexdigest() == before

    def test_target_size_mode_in_batch(self, tmp_path):
        f = img(tmp_path / "a.jpg", size=(200, 200))
        s = ImageCompressionSettings(
            mode=__import__("app.engines.image_engine", fromlist=["CompressionMode"]).CompressionMode.TARGET_SIZE,
            target_size_value=200, target_size_unit="KB", output_format="jpg",
        )
        jobs = self._jobs(f)
        summ = BatchProcessor().process(jobs, s, tmp_path / "o")
        assert summ.completed == 1
        assert jobs[0].result.target_size_bytes == 200 * 1024

    def test_empty_batch(self, tmp_path):
        s = BatchProcessor().process([], ImageCompressionSettings(), tmp_path / "o")
        assert s.total == 0 and s.completed == 0
