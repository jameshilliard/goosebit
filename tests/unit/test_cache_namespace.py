import pytest
from aiocache import caches

from goosebit.db.models import Device, User
from goosebit.device_manager import DeviceManager
from goosebit.users import UserManager, create_user


@pytest.mark.asyncio
async def test_device_id_matching_username_has_separate_cache_entries(db: None) -> None:
    await create_user("same-id", "test", ["goosebit.device.read"])

    device = await DeviceManager.get_device("same-id")
    user = await UserManager.get_user("same-id")
    assert isinstance(device, Device)
    assert isinstance(user, User)

    await caches.get("default").clear()
    user = await UserManager.get_user("same-id")
    device = await DeviceManager.get_device("same-id")
    assert isinstance(user, User)
    assert isinstance(device, Device)
