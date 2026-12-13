"""MTP folders through the Windows portable storage provider."""
import asyncio
import hashlib
import threading
from pathlib import Path
from types import SimpleNamespace
from winrt.windows.devices.enumeration import DeviceInformation
from winrt.windows.devices.portable import StorageDevice
from winrt.windows.storage import CreationCollisionOption as Collision, FileAccessMode, StorageItemTypes
from winrt.windows.storage.streams import Buffer, InputStreamOptions, DataWriter

_local = threading.local()

def wait(operation):
    async def finish():
        return await operation
    if not hasattr(_local, 'loop'):
        _local.loop = asyncio.new_event_loop()
    return _local.loop.run_until_complete(finish())

def volumes():
    devices = wait(DeviceInformation.find_all_async(StorageDevice.get_device_selector()))
    for info in devices:
        key = hashlib.sha256(info.id.encode()).hexdigest()[:20]
        try:
            phone = StorageDevice.from_id(info.id)
            for folder in wait(phone.get_folders_async()):
                yield Portable(folder, info.name, key)
        except OSError:
            continue

def reopen(value):
    for root in volumes():
        if value.startswith(str(root) + '/'):
            return root / value[len(str(root))+1:]
    raise OSError("Reconnect and unlock the original phone, then select File Transfer.")

class Stream:
    def __init__(self, file, writing):
        self.stream = wait(file.open_async(FileAccessMode.READ_WRITE if writing else FileAccessMode.READ))
        self.writing = writing
        self.closed = False

    def read(self, size):
        result = bytearray()
        while len(result) < size:
            n = size - len(result)
            buf = wait(self.stream.read_async(Buffer(n), n, InputStreamOptions.NONE))
            if not buf.length:
                break
            result.extend(bytes(buf)[:buf.length])
        return bytes(result)

    def write(self, data):
        writer = DataWriter()
        writer.write_bytes(data)
        if wait(self.stream.write_async(writer.detach_buffer())) != len(data):
            raise IOError("Incomplete phone write")
        return len(data)

    def close(self):
        if not self.closed:
            self.closed = True
            try:
                if self.writing and not wait(self.stream.flush_async()):
                    raise IOError("Phone did not confirm write")
            finally:
                self.stream.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

class Portable:
    def __init__(self, folder, phone, key, rel=Path()):
        self.folder, self.phone, self.key, self.rel = folder, phone, key, rel
        self.name = rel.name or folder.name
        self.created = None

    def __str__(self):
        return f"mtp://{self.key}/{self.folder.name}" + ("/"+self.rel.as_posix() if self.rel.parts else "")

    def __lt__(self, other):
        return self.rel < other.rel

    def __truediv__(self, value):
        part = Path(value)
        if part.anchor or any(x in ('.','..') or ':' in x or x.endswith((' ','.')) or Path(x).is_reserved() for x in part.parts):
            raise ValueError("Invalid phone path")
        return Portable(self.folder,self.phone,self.key,self.rel/part)

    @property
    def parent(self):
        return Portable(self.folder,self.phone,self.key,self.rel.parent) if len(self.rel.parts)>1 else self.root

    @property
    def root(self):
        return Portable(self.folder,self.phone,self.key)

    def __eq__(self, other):
        return isinstance(other, Portable) and str(self)==str(other)

    def relative_to(self, other):
        return self.rel.relative_to(other.rel)

    def resolve(self):
        return Path("MTP",self.key,self.folder.name,self.rel)

    def directory(self, create=False):
        current = self.folder
        for name in self.rel.parts:
            current = wait(current.create_folder_async(name, Collision.OPEN_IF_EXISTS) if create else current.get_folder_async(name))
        return current

    def mkdir(self, **kwargs):
        self.directory(True)

    def item(self):
        if not self.rel.parts:
            return self.folder
        parent = self.folder
        for name in self.rel.parts[:-1]:
            if wait(parent.try_get_item_async(name)) is None:
                return None
            parent = wait(parent.get_folder_async(name))
        return wait(parent.try_get_item_async(self.name))

    def exists(self):
        return self.item() is not None

    def is_dir(self):
        obj = self.item()
        return obj is not None and obj.is_of_type(StorageItemTypes.FOLDER)

    def is_file(self):
        obj = self.item()
        return obj is not None and obj.is_of_type(StorageItemTypes.FILE)

    def is_symlink(self):
        return False

    def stat(self):
        return SimpleNamespace(st_size=wait(self.item().get_basic_properties_async()).size)

    def iterdir(self):
        for item in wait(self.directory().get_items_async()):
            if Path(item.name).name != item.name or not item.name:
                raise ValueError("Invalid phone filename")
            yield self / item.name

    def rglob(self, pattern):
        for item in self.iterdir():
            yield item
            if item.is_dir():
                yield from item.rglob(pattern)

    def open(self, mode):
        parent = self.parent.directory()
        if mode == "rb":
            return Stream(wait(parent.get_file_async(self.name)),False)
        if mode != "xb":
            raise ValueError(mode)
        if self.exists():
            raise FileExistsError(self.name)
        self.created = wait(parent.create_file_async(self.name, Collision.FAIL_IF_EXISTS))
        try:
            return Stream(self.created,True)
        except Exception:
            self.unlink()
            raise

    def unlink(self, **kwargs):
        if self.created is not None:
            wait(self.created.delete_async())
            self.created = None
