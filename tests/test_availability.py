from scripts.check_availability import classify_error


def test_private_video_is_unavailable_to_public_viewers():
    assert classify_error("Private video. If the owner granted access, sign in.") == "unavailable"


def test_removed_video_is_unavailable():
    assert classify_error("This video has been removed by the uploader") == "unavailable"


def test_copyright_blocked_video_is_unavailable():
    assert classify_error("Video unavailable. It was blocked due to the claimed content by a rights holder") == "unavailable"


def test_region_restriction_is_not_mislabeled_as_deleted():
    assert classify_error("The uploader has not made this video available in your country") == "restricted_or_unresolved"


def test_age_gate_is_restricted():
    assert classify_error("Sign in to confirm your age") == "restricted_or_unresolved"


def test_unclassified_extractor_failure_is_error():
    assert classify_error("Temporary network connection reset") == "error"
