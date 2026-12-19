"""
回归测试：上传文件存储模式

背景：生产库 uploaded_file.file_data 为 NOT NULL，
旧代码在 OSS 上传成功时写入 None，导致所有上传接口 500。
另外 OSS 桶为私有读，直接返回 oss_url 会 403，必须使用签名URL。
"""
import pytest

from app.api.v1 import files as files_module
from app.api.v1 import upload as upload_module
from app.models.uploaded_file import UploadedFile


def test_oss_mode_keeps_file_data_not_null(monkeypatch):
    """OSS 上传成功时 file_data 必须是空字节而不是 None，避免 NotNullViolation"""
    monkeypatch.setattr(
        upload_module, "_upload_to_oss",
        lambda content, upload_date, stored_filename, content_type: "https://oss.example.com/uploads/20261218/a.jpg"
    )

    storage_type, oss_url, file_data = upload_module._store_upload(
        b"image-bytes", "20261218", "a.jpg", "image/jpeg"
    )

    assert storage_type == "oss"
    assert oss_url == "https://oss.example.com/uploads/20261218/a.jpg"
    assert file_data is not None
    assert file_data == b""


def test_oss_unavailable_falls_back_to_database(monkeypatch):
    """OSS 不可用时降级为数据库存储，file_data 必须是原始内容"""
    monkeypatch.setattr(
        upload_module, "_upload_to_oss",
        lambda content, upload_date, stored_filename, content_type: None
    )

    storage_type, oss_url, file_data = upload_module._store_upload(
        b"image-bytes", "20261218", "a.jpg", "image/jpeg"
    )

    assert storage_type == "database"
    assert oss_url is None
    assert file_data == b"image-bytes"


class _FakeOssService:
    is_available = True

    def generate_signed_url(self, oss_key: str, expires: int = 3600) -> str:
        return f"https://sstcp2026.oss-cn-shanghai.aliyuncs.com/{oss_key}?Signature=test&Expires={expires}"


def test_oss_read_uses_signed_url(monkeypatch):
    """私有桶场景下必须返回签名URL，公开URL会403"""
    monkeypatch.setattr(files_module, "get_oss_service", lambda: _FakeOssService())

    signed_url = files_module._get_oss_signed_url("/uploads/20261218/a.jpg")

    assert signed_url is not None
    assert signed_url.startswith("https://sstcp2026.oss-cn-shanghai.aliyuncs.com/uploads/20261218/a.jpg")
    assert "Signature=test" in signed_url


def test_oss_redirect_requires_signed_url(monkeypatch):
    """签名URL生成失败时不能回退到公开URL重定向"""
    monkeypatch.setattr(files_module, "get_oss_service", lambda: _FakeOssService())
    monkeypatch.setattr(files_module, "_get_oss_signed_url", lambda file_path: None)

    uploaded_file = UploadedFile(
        file_id="test-file-id",
        stored_filename="a.jpg",
        file_size=1,
        upload_date="20261218",
        storage_type="oss",
        oss_url="https://sstcp2026.oss-cn-shanghai.aliyuncs.com/uploads/20261218/a.jpg",
        file_path="/uploads/20261218/a.jpg",
    )

    with pytest.raises(Exception) as exc_info:
        files_module._oss_redirect(uploaded_file)

    assert getattr(exc_info.value, "status_code", None) == 503


def test_oss_service_forces_https_scheme():
    """HTTPS 站点下签名URL必须是 https，否则会被浏览器按混合内容拦截"""
    from app.utils.oss_service import OSSService

    service = OSSService.__new__(OSSService)
    service._endpoint = "oss-cn-shanghai.aliyuncs.com"
    service._bucket_name = "sstcp2026"
    service._cdn_domain = ""

    assert service._endpoint_with_scheme() == "https://oss-cn-shanghai.aliyuncs.com"
    assert service.get_file_url("uploads/20261218/a.jpg") == (
        "https://sstcp2026.oss-cn-shanghai.aliyuncs.com/uploads/20261218/a.jpg"
    )
