from app.processing.location import normalize_location
from app.processing.pii_masker import find_pii_leaks, mask_pii


def test_masks_name_email_phone_and_keeps_city():
    result = mask_pii("ỨNG VIÊN: TRẦN MINH KHOA\nĐịa điểm: Quận 1, TP.HCM\nSĐT: 0901-000-001 | a@b.test")

    assert "KHOA" not in result.masked_text
    assert result.inferred_location == "Ho Chi Minh City"
    assert find_pii_leaks(result.masked_text, result.detected_names) == {}


def test_normalize_location():
    assert normalize_location("sài gòn") == "Ho Chi Minh City"
    assert normalize_location("") is None
