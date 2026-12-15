from goosebit.settings.schema import GooseBitSettings


def test_device_request_size_default() -> None:
    assert GooseBitSettings.model_fields["max_device_request_size"].default == 2 * 1024 * 1024
