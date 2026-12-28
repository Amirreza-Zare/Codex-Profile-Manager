"""Windows.UI.Notifications for an unpackaged desktop app, using the system WinRT ABI."""
import ctypes as c
from contextlib import ExitStack
from pathlib import Path
import time
from uuid import UUID
import winreg

APP = 'CodexProfileManager.Desktop'
CLSID = '{673F6D42-E447-4EC2-81CA-C43B50A884E6}'
GROUP = 'AutoStop'
MANAGER = 'Windows.UI.Notifications.ToastNotificationManager'
TOAST = 'Windows.UI.Notifications.ToastNotification'
TOAST2 = '9dfb9fd1-143a-490e-90bf-b9fba7132de7'
P = c.c_void_p
U = c.c_uint32
runtime = c.WinDLL('combase')
kernel = c.WinDLL('kernel32')


def packaged():
    # A child started by a Store app can inherit that app's toast identity.
    return kernel.GetCurrentPackageFullName(c.byref(U()), None) != 15700  # APPMODEL_ERROR_NO_PACKAGE


def _check(hr):
    if hr < 0:
        raise OSError('Windows notification error 0x%08x' % (hr & 0xffffffff))


def _method(obj, slot, *signature):
    # IUnknown slots 0..2, IInspectable slots 3..5, interface methods from 6.
    address = c.cast(obj, c.POINTER(c.POINTER(P)))[0][slot]
    return c.WINFUNCTYPE(c.c_int32, P, *signature)(address)


def _guid(text):
    return UUID(text).bytes_le


class _Scope(ExitStack):
    """Own all COM references and HSTRINGs for a single call or a tray session."""
    def string(self, value):
        out = P()
        _check(runtime.WindowsCreateString(c.c_wchar_p(value), len(value.encode('utf-16-le'))//2, c.byref(out)))
        self.callback(runtime.WindowsDeleteString, out)
        return out

    def get(self, function, *args):
        out = P()
        _check(function(*args, c.byref(out)))
        if not out:
            raise OSError('Windows returned no interface.')
        self.callback(_method(out, 2), out)
        return out

    def factory(self, name, iid):
        return self.get(runtime.RoGetActivationFactory, self.string(name), _guid(iid))

    def query(self, obj, iid):
        return self.get(_method(obj, 0, P, P), obj, _guid(iid))


def _register():
    # Only the notification sender, never a command, URL handler or startup task.
    path = 'Software\\Classes\\AppUserModelId\\' + APP
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        data = {'CustomActivator': CLSID, 'DisplayName': 'Codex Profile Manager',
                'IconUri': str(Path(__file__).with_name('notification.png').resolve()),
                'IconBackgroundColor': '0'}
        for name, value in data.items():
            try:
                current = winreg.QueryValueEx(key, name)[0]
                if name == 'CustomActivator' and current != CLSID:
                    raise OSError('Notification sender is already in use.')
                if current == value:
                    continue
            except FileNotFoundError:
                pass
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)


class _Activation:
    """Local COM callback. No permanent COM server or command in the registry."""
    def __init__(self, clicked):
        unknown = _guid('00000000-0000-0000-C000-000000000046')
        factory = _guid('00000001-0000-0000-C000-000000000046')
        callback = _guid('53E31837-6600-4A81-9395-75CFFE746F94')
        self.keep = []

        def interface(iid, *methods):
            # The tray owns both singletons for the entire registration lifetime.
            def query(this, requested, output):
                if c.string_at(requested, 16) not in (unknown, iid):
                    output[0] = None
                    return -2147467262  # E_NOINTERFACE
                output[0] = this
                return 0

            functions = [(query, P, c.POINTER(P)), (lambda this: 2,), (lambda this: 1,), *methods]
            callbacks = [c.WINFUNCTYPE(c.c_int32, P, *args)(fn) for fn, *args in functions]
            table = (P * len(callbacks))(*(c.cast(fn, P) for fn in callbacks))
            obj = c.pointer(c.cast(table, P))
            self.keep.extend([callbacks, table, obj])
            return c.cast(obj, P), query

        def activate(this, app, token, inputs, count):
            if app == APP and token and not count:
                clicked(token)
            return 0

        instance, query = interface(callback, (activate, c.c_wchar_p, c.c_wchar_p, P, U))

        def create(this, outer, requested, output):
            if outer:
                return -2147221232  # CLASS_E_NOAGGREGATION
            return query(instance.value, requested, output)

        server, _ = interface(factory, (create, P, P, c.POINTER(P)), (lambda this, lock: 0, c.c_int))
        self.cookie = U()
        _check(runtime.CoRegisterClassObject(_guid(CLSID), server, 4, 1, c.byref(self.cookie)))

    def close(self):
        runtime.CoRevokeClassObject(self.cookie)


class WindowsToasts:
    def __init__(self, clicked=None):
        if packaged():
            raise OSError('The notification sender requires its own app identity.')
        _register()
        with _Scope() as s:
            _check(runtime.RoInitialize(1))  # RO_INIT_MULTITHREADED
            s.callback(runtime.RoUninitialize)
            if clicked:
                self.activation = _Activation(clicked)
                s.callback(self.activation.close)
            self.app, self.group = s.string(APP), s.string(GROUP)
            mgr = s.factory(MANAGER, '50ac103f-d235-4598-bbef-98fe4d1a3ad4')
            self.notifier = s.get(_method(mgr, 7, P, P), mgr, self.app)
            mgr2 = s.factory(MANAGER, '7ab93c52-0e48-4750-ba9d-1a4113981847')
            self.history = s.get(_method(mgr2, 6, P), mgr2)
            self.history2 = s.query(self.history, '3bc3d253-2f31-4092-9129-8ad5abf067da')
            self.factory = s.factory(TOAST, '04124b20-82c6-4229-b109-fd9ed4662b53')
            self.values = s.factory('Windows.Foundation.PropertyValue', '629bdbc8-d932-4ff4-96b9-8d96c5c1e858')
            self.document = s.string('Windows.Data.Xml.Dom.XmlDocument')
            self.scope = s.pop_all()

    def close(self):
        self.scope.close()

    def show(self, tag, xml, seconds, silent=False):
        with _Scope() as s:
            doc = s.get(runtime.RoActivateInstance, self.document)
            io = s.query(doc, '6cd0e74e-ee65-4489-9ebf-ca43e87ba637')  # IXmlDocumentIO
            _check(_method(io, 6, P)(io, s.string(xml)))
            dom = s.query(doc, 'f7f3a506-1e87-42d6-bcfb-b8c809fa5494')
            toast = s.get(_method(self.factory, 6, P, P), self.factory, dom)
            props = s.query(toast, TOAST2)
            _check(_method(props, 6, P)(props, s.string(tag)))
            _check(_method(props, 8, P)(props, self.group))
            _check(_method(props, 10, c.c_ubyte)(props, silent))
            # IReference<DateTime> in 100 ns units since 1601. Even a crashed
            # tray cannot leave an actionable notification there indefinitely.
            ticks = int((time.time() + seconds + 11644473600) * 10000000)
            expiry = s.get(_method(self.values, 21, c.c_int64, P), self.values, ticks)
            expiry_ref = s.query(expiry, '5541d8a7-497c-5aa4-86fc-7713adbf2a2c')
            _check(_method(toast, 7, P)(toast, expiry_ref))
            _check(_method(self.notifier, 6, P)(self.notifier, toast))

    def contains(self, tag):
        # Only this sender's own history. Never restore a dismissed notification.
        with _Scope() as s:
            items = s.get(_method(self.history2, 7, P, P), self.history2, self.app)
            size = U()
            _check(_method(items, 7, P)(items, c.byref(size)))
            for index in range(size.value):
                item = s.get(_method(items, 6, U, P), items, index)
                props = s.query(item, TOAST2)
                for slot, expected in ((7, tag), (9, GROUP)):
                    value = P()
                    _check(_method(props, slot, P)(props, c.byref(value)))
                    s.callback(runtime.WindowsDeleteString, value)
                    result = c.c_int()
                    _check(runtime.WindowsCompareStringOrdinal(value, s.string(expected), c.byref(result)))
                    if result.value:
                        break
                else:
                    return True
            return False

    def remove(self, tag):
        with _Scope() as s:
            _check(_method(self.history, 8, P, P, P)(self.history, s.string(tag), self.group, self.app))
