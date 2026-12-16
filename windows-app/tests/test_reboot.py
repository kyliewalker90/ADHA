import unittest
from types import SimpleNamespace
from adha_pro.core.reboot import inspect_device, restart, blocked

class RebootTests(unittest.TestCase):
    def setUp(self):
        self.device = SimpleNamespace(mode="adb",state="device",serial="A")
        self.brand = "Google"
        self.listing = "A device model:Pixel\nB device"
        self.calls = []
        self.userspace = "no"

    def run_tool(self, args, timeout):
        self.calls.append(args)
        if args[1] == "devices":
            return 0,self.listing
        self.assertEqual(args[1:3],["-s","A"])
        return 0,{"ro.product.manufacturer":self.brand,
                  "ro.product.model":"Phone",
                  "is-userspace":"is-userspace: "+self.userspace}.get(args[-1],"")

    def route(self):
        return inspect_device(self.device,self.run_tool,str)

    def send(self, route, target):
        return restart(self.device,route,target,self.run_tool,str)

    def test_android_targets(self):
        for brand in ("Google","OnePlus","Xiaomi","Motorola"):
            self.brand = brand
            route = self.route()
            self.assertEqual(route.targets,("system","recovery","bootloader","fastboot"))
            for t in route.targets:
                self.send(route,t)
                self.assertEqual(self.calls[-1],["adb","-s","A","reboot"]+([] if t=="system" else [t]))

    def test_samsung(self):
        self.brand = "Samsung"
        route = self.route()
        self.assertNotIn("fastboot",route.targets)
        self.send(route,"download")
        self.assertEqual(self.calls[-1],["adb","-s","A","reboot","download"])

    def test_fastboot(self):
        self.device.mode = self.device.state = "fastboot"
        self.listing = "A fastboot"
        route = self.route()
        self.send(route,"recovery")
        self.assertEqual(self.calls[-1],["fastboot","-s","A","reboot","recovery"])
        self.userspace = "yes"
        self.assertNotIn("fastboot",self.route().targets)
        with self.assertRaises(ValueError):
            self.send(route,"fastboot")

    def test_recovery(self):
        self.device.state = "recovery"
        self.listing = "A recovery"
        self.assertNotIn("recovery", self.route().targets)

    def test_invalid_states(self):
        for mode,state in [("adb","unauthorized"),("adb","offline"),("adb","sideload"),("usb","connected"),("mtp","connected"),("edl","qdloader")]:
            self.device.mode,self.device.state = mode,state
            with self.assertRaises(ValueError):
                self.route()
        self.assertFalse(self.calls)

    def test_revalidate(self):
        route = self.route()
        for self.listing in ("B device","A offline","A device\nA device",""):
            with self.assertRaises(ValueError):
                self.send(route,"system")
        with self.assertRaises(ValueError):
            self.send(route,"erase")
        self.assertFalse(any("reboot" in call for call in self.calls))
