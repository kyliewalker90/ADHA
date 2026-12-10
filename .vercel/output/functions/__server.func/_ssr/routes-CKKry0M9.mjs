import { i as __toESM } from "../_runtime.mjs";
import { a as AlertDialogDescription, c as AlertDialogTitle, d as require_react, i as AlertDialogContent, n as AlertDialogAction, o as AlertDialogOverlay, r as AlertDialogCancel, s as AlertDialogPortal, t as AlertDialog, u as require_jsx_runtime } from "../_libs/@radix-ui/react-alert-dialog+[...].mjs";
import { a as Terminal, c as ScrollText, d as Menu, f as LayoutDashboard, h as Cpu, l as Printer, m as Download, n as Wrench, o as ShieldCheck, p as FileText, r as Usb, s as Settings, t as Zap, u as Package } from "../_libs/lucide-react.mjs";
import { n as toast, t as Toaster } from "../_libs/sonner.mjs";
import { t as clsx } from "../_libs/clsx.mjs";
import { t as twMerge } from "../_libs/tailwind-merge.mjs";
import { n as persist, r as create, t as createJSONStorage } from "../_libs/zustand.mjs";
import { t as format } from "../_libs/date-fns.mjs";
//#region node_modules/.nitro/vite/services/ssr/assets/routes-CKKry0M9.js
var import_react = /* @__PURE__ */ __toESM(require_react());
var import_jsx_runtime = require_jsx_runtime();
function cn(...inputs) {
	return twMerge(clsx(inputs));
}
var VIEWS = [
	{
		id: "dashboard",
		label: "Dashboard",
		icon: LayoutDashboard
	},
	{
		id: "devices",
		label: "Devices",
		icon: Usb
	},
	{
		id: "audit",
		label: "Driver audit",
		icon: ShieldCheck
	},
	{
		id: "installer",
		label: "Installer",
		icon: Package
	},
	{
		id: "repair",
		label: "Repair",
		icon: Wrench
	},
	{
		id: "mtk",
		label: "MTK toolkit",
		icon: Cpu
	},
	{
		id: "adb",
		label: "ADB",
		icon: Terminal
	},
	{
		id: "fastboot",
		label: "Fastboot",
		icon: Zap
	},
	{
		id: "reports",
		label: "Reports",
		icon: FileText
	},
	{
		id: "activity",
		label: "Activity",
		icon: ScrollText
	},
	{
		id: "settings",
		label: "Settings",
		icon: Settings
	}
];
function NavList({ view, onSelect }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("nav", {
		className: "flex flex-col gap-1",
		"aria-label": "Sections",
		children: VIEWS.map((item) => {
			const Icon = item.icon;
			const active = item.id === view;
			return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("button", {
				type: "button",
				className: cn("nav-item", active && "nav-item-active"),
				"aria-current": active ? "page" : void 0,
				onClick: () => onSelect(item.id),
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Icon, {
					className: "size-4 shrink-0",
					"aria-hidden": true
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", { children: item.label })]
			}, item.id);
		})
	});
}
function BrandMark() {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "px-3 pb-4",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "text-xs font-medium tracking-wide text-subtle",
				children: "ADHA"
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "text-base font-medium leading-snug",
				children: "Driver Health Auditor"
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "text-xs text-muted",
				children: "Pro · service bench"
			})
		]
	});
}
var STATUS_TEXT = {
	installed: ["pill-ok", "Installed"],
	missing: ["pill-bad", "Missing"],
	outdated: ["pill-warn", "Outdated"],
	conflict: ["pill-bad", "Conflict"]
};
function StatusPill({ status }) {
	const [tone, label] = STATUS_TEXT[status];
	return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
		className: cn("pill", tone),
		children: label
	});
}
function ScoreRing({ score }) {
	const radius = 52;
	const circ = 2 * Math.PI * radius;
	const offset = circ - Math.max(0, Math.min(100, score)) / 100 * circ;
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: cn("score-ring", score >= 90 ? "tone-ok" : score >= 50 ? "tone-warn" : "tone-bad"),
		"aria-label": `Readiness score ${score}`,
		children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("svg", {
			viewBox: "0 0 120 120",
			className: "score-svg",
			"aria-hidden": true,
			children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("circle", {
				cx: "60",
				cy: "60",
				r: radius,
				className: "score-track"
			}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("circle", {
				cx: "60",
				cy: "60",
				r: radius,
				className: "score-value",
				strokeDasharray: circ,
				strokeDashoffset: offset
			})]
		}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "score-num",
			children: score
		})]
	});
}
function PageIntro({ title, hint }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "mb-4",
		children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h1", {
			className: "text-xl font-medium tracking-tight",
			children: title
		}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
			className: "mt-1 max-w-3xl text-sm text-muted",
			children: hint
		})]
	});
}
function ConsolePane({ lines, onClear }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
		className: "panel",
		children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
			className: "mb-3 flex items-center justify-between gap-3",
			children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
				className: "text-sm font-medium",
				children: "Output"
			}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
				type: "button",
				className: "btn btn-ghost",
				onClick: onClear,
				children: "Clear"
			})]
		}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("pre", {
			className: "console",
			"aria-live": "polite",
			children: lines.length > 0 ? lines.join("\n") : "No output yet."
		})]
	});
}
var CATALOG = {
	adb: {
		id: "adb",
		name: "ADB Driver",
		version: "11.0",
		provider: "Google, Inc.",
		date: "2024-08-13",
		signature: "signed",
		inf: "android_winusb.inf",
		binding: "Android ADB Interface"
	},
	fastboot: {
		id: "fastboot",
		name: "Fastboot Driver",
		version: "11.0",
		provider: "Google, Inc.",
		date: "2024-08-13",
		signature: "signed",
		inf: "android_winusb.inf",
		binding: "Android Bootloader Interface"
	},
	"mtk-vcom": {
		id: "mtk-vcom",
		name: "MTK VCOM Drivers",
		version: "3.0.1632.0",
		provider: "MediaTek Inc.",
		date: "2025-11-02",
		signature: "signed",
		inf: "usbvcom.inf",
		binding: "MediaTek USB Port"
	},
	"mtk-preloader": {
		id: "mtk-preloader",
		name: "MediaTek Preloader",
		version: "1.0.30",
		provider: "MediaTek Inc.",
		date: "2025-11-02",
		signature: "signed",
		inf: "usb2ser_Win7.inf",
		binding: "MediaTek PreLoader USB VCOM (Android)"
	},
	qualcomm: {
		id: "qualcomm",
		name: "Qualcomm HS-USB QDLoader",
		version: "2.2.6.0",
		provider: "Qualcomm Incorporated",
		date: "2024-04-18",
		signature: "signed",
		inf: "qcusbser.inf",
		binding: "Qualcomm HS-USB QDLoader 9008"
	},
	samsung: {
		id: "samsung",
		name: "Samsung USB Driver",
		version: "1.7.61.0",
		provider: "Samsung Electronics Co., Ltd.",
		date: "2024-06-20",
		signature: "signed",
		inf: "ssudbus.inf",
		binding: "Samsung Mobile USB Composite Device"
	},
	usbdk: {
		id: "usbdk",
		name: "UsbDk",
		version: "1.0.22",
		provider: "UsbDk Project",
		date: "2023-01-15",
		signature: "signed",
		inf: "usbdk.inf",
		binding: "UsbDk Device"
	}
};
var DRIVER_ORDER = [
	"adb",
	"fastboot",
	"mtk-vcom",
	"mtk-preloader",
	"qualcomm",
	"samsung",
	"usbdk"
];
function installedDriver(id, over = {}) {
	return {
		...CATALOG[id],
		status: "installed",
		...over,
		id
	};
}
function missingDriver(id) {
	return {
		...CATALOG[id],
		status: "missing",
		version: "—",
		provider: "—",
		date: "—",
		signature: "na",
		binding: "Not present",
		inf: "—"
	};
}
var HEALTHY_ENV = {
	pythonInstalled: true,
	pythonVersion: "3.12.6",
	pythonOnPath: true,
	javaInstalled: true,
	javaVersion: "17.0.12",
	platformToolsInstalled: true,
	platformToolsVersion: "36.0.0",
	platformToolsOnPath: true,
	adbResponds: true,
	fastbootResponds: true,
	isAdmin: true,
	signatureEnforcement: true,
	usbdkService: "running",
	libusbOk: true,
	os: "Windows 11 Pro 24H2",
	build: "26100.2033",
	cpu: "Intel Core i7-12700",
	ramGb: 32,
	computerName: "ADHA-BENCH-01"
};
function healthyDrivers() {
	return DRIVER_ORDER.map((id) => installedDriver(id));
}
function driverOf(station, id) {
	const found = station.drivers.find((driver) => driver.id === id);
	if (!found) throw new Error(`Missing driver ${id}`);
	return found;
}
var FIX_LABELS = {
	"fix-preloader": "Reinstall the MediaTek preloader driver and rebind the port",
	"fix-vcom": "Install MediaTek USB VCOM",
	"fix-duplicate-adb": "Remove extra ADB interfaces",
	"fix-adb": "Install the Google ADB driver",
	"fix-fastboot": "Install the fastboot driver",
	"fix-qdloader": "Install Qualcomm HS-USB QDLoader 9008",
	"fix-samsung": "Install the Samsung USB driver",
	"fix-usbdk": "Install UsbDk and start the service",
	"fix-usbdk-service": "Start the UsbDk service",
	"fix-platform-tools": "Install platform-tools and add them to PATH",
	"fix-python-path": "Add Python to PATH",
	"fix-python-install": "Install Python 3.12 and add it to PATH",
	"fix-admin": "Relaunch elevated",
	"fix-signatures": "Replace unsigned packages with signed catalog copies",
	"fix-libusb": "Restore the libusb backend",
	"fix-enforcement": "Turn signature enforcement back on",
	"install-platform-tools": "Install the Android platform-tools package",
	"install-mediatek": "Install the MediaTek package",
	"install-vcom": "Install MTK VCOM Drivers",
	"install-qualcomm": "Install the Qualcomm package",
	"install-samsung": "Install the Samsung package",
	"install-usbdk": "Install the UsbDk package"
};
function clone$2(station) {
	return structuredClone(station);
}
function put(station, id, over = {}) {
	const next = installedDriver(id, over);
	const has = station.drivers.some((driver) => driver.id === id);
	return {
		...station,
		drivers: has ? station.drivers.map((driver) => driver.id === id ? next : driver) : [...station.drivers, next]
	};
}
function signAll(station) {
	return {
		...station,
		drivers: station.drivers.map((driver) => driver.status !== "missing" && driver.signature !== "signed" ? {
			...driver,
			signature: "signed",
			provider: CATALOG[driver.id].provider
		} : driver),
		extraInterfaces: station.extraInterfaces.map((item) => ({
			...item,
			signature: "signed"
		}))
	};
}
function applyFix(station, fixId) {
	let next = clone$2(station);
	let kind = "activity";
	let message = FIX_LABELS[fixId] ?? fixId;
	switch (fixId) {
		case "fix-preloader":
		case "fix-vcom":
		case "fix-adb":
		case "fix-fastboot":
		case "fix-qdloader":
		case "fix-samsung":
			next = put(next, fixId === "fix-preloader" ? "mtk-preloader" : fixId === "fix-vcom" ? "mtk-vcom" : fixId === "fix-adb" ? "adb" : fixId === "fix-fastboot" ? "fastboot" : fixId === "fix-qdloader" ? "qualcomm" : "samsung");
			kind = "install";
			break;
		case "fix-usbdk":
		case "install-usbdk":
			next = put(next, "usbdk");
			next.env = {
				...next.env,
				usbdkService: "running",
				libusbOk: true
			};
			kind = "install";
			break;
		case "fix-usbdk-service":
			next.env = {
				...next.env,
				usbdkService: "running"
			};
			break;
		case "fix-duplicate-adb":
			next = put(next, "adb");
			next = {
				...next,
				extraInterfaces: next.extraInterfaces.filter((item) => item.kind !== "adb")
			};
			kind = "install";
			break;
		case "fix-platform-tools":
			next = put(next, "adb");
			next = put(next, "fastboot");
			next.env = {
				...next.env,
				platformToolsInstalled: true,
				platformToolsOnPath: true,
				platformToolsVersion: next.env.platformToolsVersion || "36.0.0",
				adbResponds: true,
				fastbootResponds: true
			};
			kind = "install";
			break;
		case "install-platform-tools":
			next = put(next, "adb");
			next = put(next, "fastboot");
			next = {
				...next,
				extraInterfaces: next.extraInterfaces.filter((item) => item.kind !== "adb")
			};
			next.env = {
				...next.env,
				platformToolsInstalled: true,
				platformToolsOnPath: true,
				platformToolsVersion: "36.0.0",
				adbResponds: true,
				fastbootResponds: true,
				isAdmin: true
			};
			kind = "install";
			message = "Android platform-tools installed. ADB and Fastboot are on PATH, and extra ADB interfaces were removed.";
			break;
		case "install-mediatek":
			next = put(next, "mtk-vcom");
			next = put(next, "mtk-preloader");
			next = put(next, "usbdk");
			next.env = {
				...next.env,
				usbdkService: "running",
				libusbOk: true,
				pythonInstalled: true,
				pythonOnPath: true,
				pythonVersion: next.env.pythonVersion || "3.12.6",
				isAdmin: true
			};
			kind = "install";
			message = "MediaTek package installed. Preloader, UsbDk, and Python 3.12 are ready for MTKClient.";
			break;
		case "install-vcom":
			next = put(next, "mtk-vcom");
			next = put(next, "mtk-preloader");
			next.env = {
				...next.env,
				isAdmin: true
			};
			kind = "install";
			message = "MTK VCOM drivers installed. VID 0E8D is MediaTek PreLoader USB VCOM, not USB Serial Device.";
			break;
		case "install-qualcomm":
			next = put(next, "qualcomm");
			next.env = {
				...next.env,
				isAdmin: true
			};
			kind = "install";
			message = "Qualcomm package installed. HS-USB QDLoader 9008 is bound to the signed driver.";
			break;
		case "install-samsung":
			next = put(next, "samsung");
			next.env = {
				...next.env,
				isAdmin: true
			};
			kind = "install";
			message = "Samsung package installed. The composite USB driver is the current signed catalog copy.";
			break;
		case "fix-python-path":
			next.env = {
				...next.env,
				pythonInstalled: true,
				pythonOnPath: true,
				pythonVersion: next.env.pythonVersion || "3.12.6"
			};
			break;
		case "fix-python-install":
			next.env = {
				...next.env,
				pythonInstalled: true,
				pythonOnPath: true,
				pythonVersion: "3.12.6"
			};
			kind = "install";
			break;
		case "fix-admin":
			next.env = {
				...next.env,
				isAdmin: true
			};
			break;
		case "fix-signatures":
			next = signAll(next);
			kind = "install";
			break;
		case "fix-libusb":
			next.env = {
				...next.env,
				libusbOk: true
			};
			break;
		case "fix-enforcement":
			next.env = {
				...next.env,
				signatureEnforcement: true
			};
			break;
		default: return null;
	}
	return {
		station: next,
		message,
		kind
	};
}
var PACKAGES = [
	{
		id: "vcom",
		name: "MTK VCOM Drivers",
		summary: "Signed MediaTek USB VCOM set. Rebinds the preloader off usbser.sys.",
		includes: [
			"usbvcom.inf",
			"MediaTek USB Port",
			"MediaTek PreLoader USB VCOM"
		],
		fixId: "install-vcom"
	},
	{
		id: "platform-tools",
		name: "Android platform-tools",
		summary: "ADB, Fastboot, and the Google USB bootloader interfaces.",
		includes: [
			"ADB",
			"Fastboot",
			"Google USB driver 11.0"
		],
		fixId: "install-platform-tools"
	},
	{
		id: "mediatek",
		name: "MediaTek package",
		summary: "VCOM, preloader, UsbDk, and the Python runtime MTKClient needs.",
		includes: [
			"MTK USB driver",
			"VCOM driver",
			"Preloader driver",
			"UsbDk",
			"Python 3.12 on PATH"
		],
		fixId: "install-mediatek"
	},
	{
		id: "qualcomm",
		name: "Qualcomm package",
		summary: "HS-USB QDLoader 9008 for EDL and QFIL.",
		includes: ["QDLoader driver 2.2.6.0"],
		fixId: "install-qualcomm"
	},
	{
		id: "samsung",
		name: "Samsung package",
		summary: "Samsung Mobile USB composite driver for Download mode and ADB.",
		includes: ["Samsung USB Driver 1.7.61.0"],
		fixId: "install-samsung"
	},
	{
		id: "usbdk",
		name: "UsbDk package",
		summary: "UsbDk filter used by MTKClient. Starts and verifies the service.",
		includes: ["UsbDk 1.0.22", "Service autostart"],
		fixId: "install-usbdk"
	}
];
function packageReady(station, id) {
	const driver = (key) => station.drivers.find((item) => item.id === key);
	const healthy = (key) => {
		const item = driver(key);
		return item?.status === "installed" && item.signature === "signed";
	};
	if (id === "platform-tools") return station.env.platformToolsInstalled && station.env.platformToolsOnPath && station.env.adbResponds && station.env.fastbootResponds && healthy("adb") && healthy("fastboot");
	if (id === "vcom") return healthy("mtk-vcom") && healthy("mtk-preloader");
	if (id === "mediatek") return healthy("mtk-vcom") && healthy("mtk-preloader") && healthy("usbdk") && station.env.usbdkService === "running" && station.env.libusbOk && station.env.pythonInstalled && station.env.pythonOnPath;
	if (id === "qualcomm") return healthy("qualcomm");
	if (id === "samsung") return healthy("samsung");
	return healthy("usbdk") && station.env.usbdkService === "running";
}
function readinessLabel(score) {
	if (score >= 90) return "Flash Ready";
	if (score >= 75) return "Minor Issues";
	if (score >= 50) return "Driver Problems";
	return "Serious Conflicts";
}
function adbInterfaceCount(station) {
	return (driverOf(station, "adb").status === "missing" ? 0 : 1) + station.extraInterfaces.filter((item) => item.kind === "adb").length;
}
function mtkReadiness(station) {
	const pre = driverOf(station, "mtk-preloader");
	const vcom = driverOf(station, "mtk-vcom");
	const usbdk = driverOf(station, "usbdk");
	return [
		{
			id: "py",
			group: "Environment",
			label: "Python installed",
			ok: station.env.pythonInstalled,
			detail: station.env.pythonInstalled ? station.env.pythonVersion : "Python 3.12 is required for MTKClient"
		},
		{
			id: "pypath",
			group: "Environment",
			label: "Python on PATH",
			ok: station.env.pythonInstalled && station.env.pythonOnPath,
			detail: station.env.pythonOnPath ? "Interpreter resolves from PATH" : "PATH entry missing"
		},
		{
			id: "usbdk",
			group: "Drivers",
			label: "UsbDk installed",
			ok: usbdk.status === "installed" && usbdk.signature === "signed",
			detail: usbdk.status === "installed" ? `${usbdk.version} · ${usbdk.provider}` : "Package missing"
		},
		{
			id: "usbdk-svc",
			group: "Permissions",
			label: "UsbDk service",
			ok: station.env.usbdkService === "running",
			detail: station.env.usbdkService
		},
		{
			id: "pre",
			group: "Drivers",
			label: "Preloader driver",
			ok: pre.status === "installed" && pre.signature === "signed",
			detail: pre.binding
		},
		{
			id: "vcom",
			group: "Drivers",
			label: "VCOM driver",
			ok: vcom.status === "installed" && vcom.signature === "signed",
			detail: vcom.binding
		},
		{
			id: "libusb",
			group: "Drivers",
			label: "libusb backend",
			ok: station.env.libusbOk,
			detail: station.env.libusbOk ? "Compatible" : "Backend unavailable"
		}
	];
}
function mtkReady(station) {
	return mtkReadiness(station).every((check) => check.ok);
}
function advise(station, conflicts) {
	const out = [];
	const pre = driverOf(station, "mtk-preloader");
	const usbdk = driverOf(station, "usbdk");
	if (station.devices.some((device) => device.mode === "mtk-preloader") && !mtkReady(station)) {
		const causes = [];
		if (pre.status === "conflict" || /usbser|generic/i.test(pre.binding)) causes.push("Windows assigned the preloader (VID 0E8D PID 2000) to usbser.sys or another generic inbox driver.");
		if (pre.signature === "unsigned" || pre.signature === "invalid") causes.push("The MediaTek INF is unsigned or its catalog hash does not match, so Plug and Play rejected it while signature enforcement is on.");
		if (usbdk.status !== "installed" || station.env.usbdkService !== "running") causes.push("UsbDk is missing or the service is stopped, so MTKClient cannot claim the interface.");
		if (!station.env.libusbOk) causes.push("The libusb backend MTKClient expects is not available.");
		if (!station.env.pythonInstalled) causes.push("Python is not installed, so MTKClient cannot start.");
		else if (!station.env.pythonOnPath) causes.push("Python is installed but the interpreter is not on PATH for this process.");
		if (!station.env.isAdmin) causes.push("The session is not elevated. Driver-store edits and the UsbDk service will fail.");
		if (causes.length === 0) causes.push("The phone is not in the short preloader window. Power it off before connecting.");
		const steps = [];
		if (pre.status !== "installed" || pre.signature !== "signed") steps.push("Install the signed MediaTek preloader package and confirm the port is MediaTek PreLoader USB VCOM, not USB Serial Device.");
		if (usbdk.status !== "installed") steps.push("Install UsbDk and confirm the service is running.");
		else if (station.env.usbdkService !== "running") steps.push("Start the UsbDk service, then replug the cable.");
		if (!station.env.pythonInstalled || !station.env.pythonOnPath) steps.push("Install Python 3.12 and add the interpreter to the system PATH.");
		if (!station.env.libusbOk) steps.push("Repair the UsbDk / libusb backend, then retry.");
		steps.push("Power the phone off, hold Volume Down, and connect USB until the preloader port enumerates.");
		out.push({
			id: "mtk-detect",
			problem: "MTKClient cannot detect device.",
			likelyCauses: causes,
			steps,
			fixId: pre.status !== "installed" ? "fix-preloader" : "fix-usbdk"
		});
	}
	const edl = station.devices.find((device) => device.mode === "edl");
	const qd = driverOf(station, "qualcomm");
	if (edl && qd.status !== "installed") out.push({
		id: "edl",
		problem: "QFIL cannot open the QDLoader port.",
		likelyCauses: [
			"HS-USB QDLoader 9008 is bound to a generic USB serial driver.",
			"The Qualcomm driver package is missing from the driver store.",
			station.env.isAdmin ? "The COM port is present but no signed QDLoader INF owns VID 05C6 PID 9008." : "The process is not elevated, so the COM port cannot be claimed."
		],
		steps: [
			"Install the Qualcomm HS-USB QDLoader 9008 package from the driver repository.",
			`Confirm Device Manager shows Qualcomm HS-USB QDLoader 9008${edl.comPort ? ` on ${edl.comPort}` : ""}.`,
			"Reconnect the device with the EDL key combo or test points still held, then rescan."
		],
		fixId: "fix-qdloader"
	});
	if (conflicts.some((conflict) => conflict.id === "multi-adb")) out.push({
		id: "multi-adb",
		problem: "ADB drops the device or lists it as unauthorized at random.",
		likelyCauses: ["More than one driver exposes an ADB interface.", "A legacy ClockworkMod or stale OEM interface enumerates before the intended package."],
		steps: [
			"Remove the extra ADB interfaces and keep one signed package.",
			"Kill the ADB server, replug the cable, then list devices again.",
			"Do not stack a second composite ADB function on top of Google WinUSB."
		],
		fixId: "fix-duplicate-adb"
	});
	if (!station.env.platformToolsInstalled || !station.env.platformToolsOnPath) out.push({
		id: "path-tools",
		problem: "ADB and Fastboot are not available from a terminal.",
		likelyCauses: [station.env.platformToolsInstalled ? "platform-tools is installed but its folder is not on PATH." : "Android platform-tools is not installed."],
		steps: ["Install platform-tools and add that folder to the system PATH.", "Open a new elevated terminal so the updated PATH is visible."],
		fixId: "fix-platform-tools"
	});
	if (!station.env.isAdmin) out.push({
		id: "admin",
		problem: "Driver repairs will be denied.",
		likelyCauses: ["pnputil, the driver store, and service control require an elevated token."],
		steps: ["Relaunch the auditor as administrator, then run the scan again."],
		fixId: "fix-admin"
	});
	if (out.length === 0) out.push({
		id: "clear",
		problem: "No blocking fault is detected.",
		likelyCauses: ["Bindings, PATH, and services match a flash-ready station."],
		steps: ["Connect the phone in the mode you need and use ADB, Fastboot, or the matching OEM tool."]
	});
	return out;
}
function pushDriverGaps(station, conflicts) {
	const skip = /* @__PURE__ */ new Set();
	if (conflicts.some((conflict) => conflict.id === "mtk-generic")) skip.add("mtk-preloader");
	if (conflicts.some((conflict) => conflict.id === "edl-qdloader")) skip.add("qualcomm");
	for (const driver of station.drivers) {
		if (skip.has(driver.id)) continue;
		const critical = isCriticalGap(station, driver);
		if (driver.status === "missing") conflicts.push({
			id: `gap-${driver.id}`,
			severity: critical ? "critical" : "warning",
			title: `${driver.name} is missing.`,
			detail: critical ? "A connected device needs this package before the matching tool can open it." : "The station catalog expects this package even though the current phone does not require it.",
			fixId: fixForDriver(driver.id)
		});
		else if (driver.status === "outdated") conflicts.push({
			id: `old-${driver.id}`,
			severity: "warning",
			title: `${driver.name} is outdated (${driver.version}).`,
			detail: `Catalog version is newer than the copy dated ${driver.date}.`,
			fixId: fixForDriver(driver.id)
		});
		if (driver.status !== "missing" && (driver.signature === "unsigned" || driver.signature === "invalid")) conflicts.push({
			id: `sig-${driver.id}`,
			severity: driver.signature === "invalid" ? "critical" : "warning",
			title: `${driver.name} has an ${driver.signature} signature.`,
			detail: "Windows can refuse the package while signature enforcement is on, then fall back to a generic inbox driver.",
			fixId: driver.id === "mtk-preloader" ? "fix-preloader" : "fix-signatures"
		});
	}
}
function isCriticalGap(station, driver) {
	const modes = new Set(station.devices.map((device) => device.mode));
	if (driver.id === "adb" && modes.has("adb")) return true;
	if (driver.id === "fastboot" && modes.has("fastboot")) return true;
	if ((driver.id === "mtk-preloader" || driver.id === "mtk-vcom") && modes.has("mtk-preloader")) return true;
	if (driver.id === "qualcomm" && modes.has("edl")) return true;
	if (driver.id === "samsung" && station.devices.some((device) => /samsung/i.test(device.manufacturer))) return true;
	if (driver.id === "usbdk" && modes.has("mtk-preloader")) return true;
	return false;
}
function fixForDriver(id) {
	switch (id) {
		case "adb": return "fix-adb";
		case "fastboot": return "fix-fastboot";
		case "mtk-vcom": return "fix-vcom";
		case "mtk-preloader": return "fix-preloader";
		case "qualcomm": return "fix-qdloader";
		case "samsung": return "fix-samsung";
		case "usbdk": return "fix-usbdk";
	}
}
function evaluate(station) {
	const factors = [];
	let score = 100;
	const deduct = (label, delta) => {
		if (delta === 0) return;
		factors.push({
			label,
			delta
		});
		score += delta;
	};
	for (const driver of station.drivers) {
		if (driver.status === "missing") deduct(`${driver.name} missing`, -8);
		else if (driver.status === "outdated") deduct(`${driver.name} outdated`, -5);
		else if (driver.status === "conflict") deduct(`${driver.name} conflict`, -14);
		if (driver.status !== "missing" && driver.signature === "unsigned") deduct(`${driver.name} unsigned`, -6);
		if (driver.status !== "missing" && driver.signature === "invalid") deduct(`${driver.name} invalid signature`, -8);
	}
	const extras = station.extraInterfaces.filter((item) => item.kind === "adb");
	if (extras.length > 0) deduct(`${extras.length} extra ADB interface${extras.length === 1 ? "" : "s"}`, -4 * extras.length);
	for (const extra of extras) {
		if (extra.signature === "unsigned") deduct(`${extra.name} unsigned`, -6);
		if (extra.signature === "invalid") deduct(`${extra.name} invalid signature`, -8);
	}
	const env = station.env;
	if (!env.platformToolsInstalled) deduct("Platform-tools missing", -12);
	else if (!env.platformToolsOnPath) deduct("Platform-tools not on PATH", -6);
	if (!env.pythonInstalled) deduct("Python missing", -4);
	else if (!env.pythonOnPath) deduct("Python not on PATH", -3);
	if (!env.javaInstalled) deduct("Java missing", -2);
	if (!env.isAdmin) deduct("Not running as administrator", -4);
	const usbdk = driverOf(station, "usbdk");
	if (usbdk.status !== "missing" && env.usbdkService === "stopped") deduct("UsbDk service stopped", -5);
	if (!env.libusbOk) deduct("libusb backend unavailable", -4);
	if (!env.signatureEnforcement) deduct("Signature enforcement disabled", -4);
	if (station.devices.some((device) => device.mode === "adb") && env.platformToolsInstalled && !env.adbResponds) deduct("ADB server not responding", -5);
	if (station.devices.some((device) => device.mode === "fastboot") && env.platformToolsInstalled && !env.fastbootResponds) deduct("Fastboot not responding", -5);
	score = Math.max(0, Math.min(100, score));
	const conflicts = [];
	const pre = driverOf(station, "mtk-preloader");
	if (pre.status === "conflict" || /usbser|generic microsoft/i.test(pre.binding)) conflicts.push({
		id: "mtk-generic",
		severity: "critical",
		title: "MediaTek Preloader device is currently assigned to a generic Microsoft USB driver.",
		detail: `Binding is “${pre.binding}”. SP Flash Tool and MTKClient will not open the port until the MediaTek INF owns VID 0E8D.`,
		fixId: "install-vcom"
	});
	if (adbInterfaceCount(station) > 1) {
		const names = [driverOf(station, "adb").status === "missing" ? null : driverOf(station, "adb").binding, ...extras.map((item) => item.name)].filter(Boolean);
		conflicts.push({
			id: "multi-adb",
			severity: "warning",
			title: "Multiple ADB interfaces detected. Flashing issues may occur.",
			detail: `Interfaces: ${names.join(", ")}.`,
			fixId: "fix-duplicate-adb"
		});
	}
	if (station.devices.some((device) => device.mode === "edl") && driverOf(station, "qualcomm").status !== "installed") {
		const port = station.devices.find((device) => device.mode === "edl")?.comPort;
		conflicts.push({
			id: "edl-qdloader",
			severity: "critical",
			title: "Qualcomm HS-USB QDLoader 9008 is on the bus without a working QDLoader driver.",
			detail: `QFIL needs the Qualcomm driver on VID 05C6 PID 9008${port ? ` (${port})` : ""}, not a generic serial driver.`,
			fixId: "fix-qdloader"
		});
	}
	if (!env.pythonInstalled || !env.pythonOnPath) conflicts.push({
		id: "python-path",
		severity: "warning",
		title: env.pythonInstalled ? "Python is installed but not on PATH." : "Python is not installed.",
		detail: "MTKClient resolves the interpreter from PATH.",
		fixId: env.pythonInstalled ? "fix-python-path" : "fix-python-install"
	});
	if (!env.platformToolsInstalled || !env.platformToolsOnPath) conflicts.push({
		id: "tools-path",
		severity: env.platformToolsInstalled ? "warning" : "critical",
		title: env.platformToolsInstalled ? "ADB and Fastboot are installed but not on PATH." : "Android platform-tools is missing.",
		detail: "The auditor and every flash console call adb.exe and fastboot.exe from PATH.",
		fixId: "fix-platform-tools"
	});
	if (!env.isAdmin) conflicts.push({
		id: "admin",
		severity: "warning",
		title: "Auditor is not running elevated.",
		detail: "pnputil, driver-store changes, and UsbDk service control need an administrator token.",
		fixId: "fix-admin"
	});
	if (usbdk.status !== "missing" && env.usbdkService === "stopped") conflicts.push({
		id: "usbdk-stopped",
		severity: "warning",
		title: "UsbDk is installed but the service is stopped.",
		detail: "MTKClient cannot claim the preloader interface until UsbDk is running.",
		fixId: "fix-usbdk-service"
	});
	if (!env.libusbOk) conflicts.push({
		id: "libusb",
		severity: "warning",
		title: "libusb compatibility check failed.",
		detail: "MTKClient’s UsbDk backend did not respond. Reinstall UsbDk rather than a random libusb filter.",
		fixId: "fix-libusb"
	});
	if (!env.signatureEnforcement) conflicts.push({
		id: "testsigning",
		severity: "warning",
		title: "Driver signature enforcement is disabled.",
		detail: "Test-signing lets unsigned packages load. Turn enforcement back on after the signed catalog is installed.",
		fixId: "fix-enforcement"
	});
	for (const extra of extras) if (extra.signature === "unsigned" || extra.signature === "invalid") conflicts.push({
		id: `sig-${extra.id}`,
		severity: extra.signature === "invalid" ? "critical" : "warning",
		title: `${extra.name} has an ${extra.signature} signature.`,
		detail: "Remove this interface. Do not disable signature enforcement to keep it.",
		fixId: "fix-duplicate-adb"
	});
	pushDriverGaps(station, conflicts);
	return {
		score,
		label: readinessLabel(score),
		factors,
		conflicts,
		advice: advise(station, conflicts)
	};
}
function readinessChecks(station) {
	const env = station.env;
	const checks = [
		{
			id: "python",
			group: "Environment",
			label: "Python",
			ok: env.pythonInstalled && env.pythonOnPath,
			detail: env.pythonInstalled ? `${env.pythonVersion}${env.pythonOnPath ? "" : " · not on PATH"}` : "Not installed"
		},
		{
			id: "java",
			group: "Environment",
			label: "Java",
			ok: env.javaInstalled,
			detail: env.javaInstalled ? env.javaVersion : "Not installed"
		},
		{
			id: "tools",
			group: "Environment",
			label: "Platform-tools",
			ok: env.platformToolsInstalled && env.platformToolsOnPath,
			detail: env.platformToolsInstalled ? `${env.platformToolsVersion}${env.platformToolsOnPath ? "" : " · not on PATH"}` : "Not installed"
		},
		{
			id: "env-adb",
			group: "Environment",
			label: "ADB",
			ok: env.adbResponds && env.platformToolsOnPath,
			detail: env.adbResponds ? "Server responds" : "No response"
		},
		{
			id: "env-fastboot",
			group: "Environment",
			label: "Fastboot",
			ok: env.fastbootResponds && env.platformToolsOnPath,
			detail: env.fastbootResponds ? "Binary responds" : "No response"
		}
	];
	for (const driver of station.drivers) checks.push({
		id: `driver-${driver.id}`,
		group: "Drivers",
		label: driver.name,
		ok: driver.status === "installed" && driver.signature === "signed",
		detail: `${driver.status} · ${driver.version}`
	});
	checks.push({
		id: "admin",
		group: "Permissions",
		label: "Administrator",
		ok: env.isAdmin,
		detail: env.isAdmin ? "Elevated" : "Standard user"
	}, {
		id: "sig",
		group: "Permissions",
		label: "Signature enforcement",
		ok: env.signatureEnforcement,
		detail: env.signatureEnforcement ? "Enforced" : "Disabled"
	}, {
		id: "usbdk-svc",
		group: "Permissions",
		label: "UsbDk service",
		ok: env.usbdkService === "running",
		detail: env.usbdkService
	});
	return checks;
}
function isLocalPackage(id) {
	return id === "mediatek" || id === "qualcomm" || id === "samsung" || id === "usbdk";
}
function portInf(options) {
	const modelLines = options.models.flatMap((model) => model.ids.map((id) => `%${model.key}% = ${model.key}, ${id}`)).join("\n");
	const sections = options.models.map((model) => `[${model.key}.NT]
Include=usbser.inf
Needs=UsbSerial_Install.NT
AddReg=${model.key}.AddReg

[${model.key}.NT.Services]
Include=usbser.inf
Needs=UsbSerial_Install.NT.Services

[${model.key}.NT.Hw]
Include=usbser.inf
Needs=UsbSerial_Install.NT.Hw
AddReg=${model.key}.AddReg

[${model.key}.AddReg]
HKR,,FriendlyName,,%${model.key}%
`).join("\n");
	const strings = options.models.map((model) => `${model.key}="${model.label}"`).join("\n");
	return `; Local package. Binds the hardware ID to the inbox usbser.sys driver.
[Version]
Signature="$Windows NT$"
Class=Ports
ClassGuid={4D36E978-E325-11CE-BFC1-08002BE10318}
Provider=%Provider%
DriverVer=${options.date},${options.version}
PnpLockdown=1

[Manufacturer]
%Provider%=Models,NTamd64,NTarm64

[Models.NTamd64]
${modelLines}

[Models.NTarm64]
${modelLines}

${sections}
[Strings]
Provider="ADHA Local"
${strings}
`;
}
var USBVCOM = portInf({
	version: "3.0.1632.0",
	date: "11/02/2025",
	models: [{
		key: "UsbPort",
		label: "MediaTek USB Port",
		ids: ["USB\\VID_0E8D&PID_0003", "USB\\VID_0E8D&PID_0023&MI_00"]
	}]
});
var PRELOADER = portInf({
	version: "1.0.30.0",
	date: "11/02/2025",
	models: [{
		key: "Preloader",
		label: "MediaTek PreLoader USB VCOM (Android)",
		ids: [
			"USB\\VID_0E8D&PID_2000",
			"USB\\VID_0E8D&PID_2001",
			"USB\\VID_0E8D&PID_2007"
		]
	}]
});
var QDLOADER = portInf({
	version: "2.2.6.0",
	date: "04/18/2024",
	models: [{
		key: "QDLoader",
		label: "Qualcomm HS-USB QDLoader 9008",
		ids: ["USB\\VID_05C6&PID_9008", "USB\\VID_05C6&PID_9008&MI_00"]
	}]
});
function winusbInf(options) {
	const modelLines = options.models.flatMap((model) => model.ids.map((id) => `%${model.key}% = ${model.key}, ${id}`)).join("\n");
	const sections = options.models.map((model) => `[${model.key}.NT]
Include=winusb.inf
Needs=WINUSB.NT

[${model.key}.NT.Services]
Include=winusb.inf
Needs=WINUSB.NT.Services

[${model.key}.NT.HW]
Include=winusb.inf
Needs=WINUSB.NT.HW
AddReg=${model.key}.AddReg

[${model.key}.AddReg]
HKR,,FriendlyName,,%${model.key}%
`).join("\n");
	const strings = options.models.map((model) => `${model.key}="${model.label}"`).join("\n");
	return `; Local package. Binds the hardware ID to the inbox WinUSB driver.
[Version]
Signature="$Windows NT$"
Class=USBDevice
ClassGuid={88BAE032-5A81-49f0-BC3D-A4FF138216D6}
Provider=%Provider%
DriverVer=${options.date},${options.version}
PnpLockdown=1

[Manufacturer]
%Provider%=Models,NTamd64,NTarm64

[Models.NTamd64]
${modelLines}

[Models.NTarm64]
${modelLines}

${sections}
[Strings]
Provider="ADHA Local"
${strings}
`;
}
var SAMSUNG_BUS = winusbInf({
	version: "1.7.61.0",
	date: "06/20/2024",
	models: [{
		key: "Composite",
		label: "Samsung Mobile USB Composite Device",
		ids: [
			"USB\\VID_04E8&PID_685D",
			"USB\\VID_04E8&PID_6860",
			"USB\\VID_04E8&PID_6864",
			"USB\\VID_04E8&PID_6865"
		]
	}]
});
var SAMSUNG_ADB = winusbInf({
	version: "1.7.61.0",
	date: "06/20/2024",
	models: [{
		key: "Adb",
		label: "Samsung Android ADB Interface",
		ids: [
			"USB\\VID_04E8&PID_6860&MI_03",
			"USB\\VID_04E8&PID_685D&MI_02",
			"USB\\VID_04E8&PID_6860&MI_02"
		]
	}]
});
var INF_TEXT = {
	mediatek: {
		"usbvcom.inf": USBVCOM,
		"usb2ser_Win7.inf": PRELOADER
	},
	qualcomm: { "qcusbser.inf": QDLOADER },
	samsung: {
		"ssudbus.inf": SAMSUNG_BUS,
		"ssudadb.inf": SAMSUNG_ADB
	},
	usbdk: {}
};
var SPECS = {
	mediatek: {
		title: "MediaTek package",
		version: "3.0.1632.0",
		note: "usbvcom.inf and usb2ser_Win7.inf. VID 0E8D binds to inbox usbser.sys."
	},
	qualcomm: {
		title: "Qualcomm package",
		version: "2.2.6.0",
		note: "qcusbser.inf. VID 05C6 PID 9008 binds to inbox usbser.sys."
	},
	samsung: {
		title: "Samsung package",
		version: "1.7.61.0",
		note: "ssudbus.inf and ssudadb.inf. VID 04E8 binds to inbox WinUSB. Odin still prefers Samsung's signed bus driver if this binding is not enough."
	},
	usbdk: {
		title: "UsbDk package",
		version: "1.0.22",
		note: "UsbDk Runtime Library 1.0.22, Apache-2.0, daynix. The Windows project ships UsbDk_1.0.22_x64.msi. Install runs msiexec /i UsbDk_1.0.22_x64.msi /qn /norestart.",
		files: ["UsbDk_1.0.22_x64.msi"]
	}
};
function localPackageFiles(id) {
	const spec = SPECS[id];
	const infs = INF_TEXT[id];
	const manifest = {
		id,
		name: spec.title,
		version: spec.version,
		source: "local",
		infs: spec.files ?? Object.keys(infs),
		note: spec.note
	};
	return [
		{
			name: "package.json",
			text: `${JSON.stringify(manifest, null, 2)}\n`
		},
		{
			name: "README.txt",
			text: [
				`${spec.title} ${spec.version}`,
				"Source: local",
				spec.note,
				""
			].join("\n")
		},
		...Object.entries(infs).map(([name, text]) => ({
			name,
			text
		}))
	];
}
function localPackagePath(id) {
	return `D:\\ADHA\\driver-repository\\${id}`;
}
function localPackageZip(id) {
	return zipStored(localPackageFiles(id).map((file) => ({
		name: `${id}/${file.name}`,
		data: encode(file.text)
	})));
}
function downloadLocalPackage(id) {
	const bytes = localPackageZip(id);
	const blob = new Blob([Uint8Array.from(bytes)], { type: "application/zip" });
	const url = URL.createObjectURL(blob);
	const link = document.createElement("a");
	link.href = url;
	link.download = `adha-${id}-local.zip`;
	link.click();
	URL.revokeObjectURL(url);
}
function encode(text) {
	return new TextEncoder().encode(text);
}
function zipStored(files) {
	const locals = [];
	const centrals = [];
	let offset = 0;
	for (const file of files) {
		const name = encode(file.name);
		const crc = crc32(file.data);
		const local = new Uint8Array(30 + name.length + file.data.length);
		const view = new DataView(local.buffer);
		view.setUint32(0, 67324752, true);
		view.setUint16(4, 20, true);
		view.setUint16(8, 0, true);
		view.setUint32(14, crc, true);
		view.setUint32(18, file.data.length, true);
		view.setUint32(22, file.data.length, true);
		view.setUint16(26, name.length, true);
		local.set(name, 30);
		local.set(file.data, 30 + name.length);
		locals.push(local);
		const central = new Uint8Array(46 + name.length);
		const centralView = new DataView(central.buffer);
		centralView.setUint32(0, 33639248, true);
		centralView.setUint16(4, 20, true);
		centralView.setUint16(6, 20, true);
		centralView.setUint32(16, crc, true);
		centralView.setUint32(20, file.data.length, true);
		centralView.setUint32(24, file.data.length, true);
		centralView.setUint16(28, name.length, true);
		centralView.setUint32(42, offset, true);
		central.set(name, 46);
		centrals.push(central);
		offset += local.length;
	}
	const centralSize = centrals.reduce((sum, part) => sum + part.length, 0);
	const end = /* @__PURE__ */ new Uint8Array(22);
	const endView = new DataView(end.buffer);
	endView.setUint32(0, 101010256, true);
	endView.setUint16(8, files.length, true);
	endView.setUint16(10, files.length, true);
	endView.setUint32(12, centralSize, true);
	endView.setUint32(16, offset, true);
	const total = offset + centralSize + end.length;
	const out = new Uint8Array(total);
	let cursor = 0;
	for (const part of [
		...locals,
		...centrals,
		end
	]) {
		out.set(part, cursor);
		cursor += part.length;
	}
	return out;
}
var CRC_TABLE = /* @__PURE__ */ new Uint32Array(256);
for (let index = 0; index < 256; index += 1) {
	let value = index;
	for (let bit = 0; bit < 8; bit += 1) value = value & 1 ? 3988292384 ^ value >>> 1 : value >>> 1;
	CRC_TABLE[index] = value >>> 0;
}
function crc32(data) {
	let crc = 4294967295;
	for (const byte of data) crc = CRC_TABLE[(crc ^ byte) & 255] ^ crc >>> 8;
	return (crc ^ 4294967295) >>> 0;
}
function clone$1(value) {
	return structuredClone(value);
}
var pixel = {
	id: "pixel-ready",
	label: "Pixel 8 Pro · flash ready",
	description: "Google phone in Android mode. One signed driver stack and platform-tools on PATH. Samsung package is one revision behind.",
	drivers: healthyDrivers().map((driver) => driver.id === "samsung" ? {
		...driver,
		status: "outdated",
		version: "1.7.23.0",
		date: "2021-03-02"
	} : driver),
	extraInterfaces: [],
	devices: [{
		id: "pixel8",
		mode: "adb",
		name: "Pixel 8 Pro",
		model: "GP4BC",
		manufacturer: "Google",
		androidVersion: "15",
		serial: "3A2F91C8B1",
		bootloader: "locked",
		vid: "18D1",
		pid: "4EE7",
		comPort: "",
		stateLabel: "device"
	}],
	env: {
		...HEALTHY_ENV,
		computerName: "ADHA-BENCH-01"
	}
};
var shop = {
	id: "shop-fastboot",
	label: "Shop PC · Pixel 7 fastboot",
	description: "Bootloader cable session. Fastboot and Samsung packages are old, Python is off PATH, and UsbDk is stopped.",
	drivers: healthyDrivers().map((driver) => {
		if (driver.id === "fastboot") return {
			...driver,
			status: "outdated",
			version: "10.0",
			date: "2021-01-08"
		};
		if (driver.id === "samsung") return {
			...driver,
			status: "outdated",
			version: "1.7.23.0",
			date: "2021-03-02"
		};
		return driver;
	}),
	extraInterfaces: [],
	devices: [{
		id: "pixel7",
		mode: "fastboot",
		name: "Pixel 7",
		model: "GVU6C",
		manufacturer: "Google",
		androidVersion: "15",
		serial: "28111JECF01234",
		bootloader: "locked",
		vid: "18D1",
		pid: "4EE0",
		comPort: "",
		stateLabel: "fastboot"
	}],
	env: {
		...HEALTHY_ENV,
		computerName: "SHOP-PC-04",
		cpu: "Intel Core i5-12400",
		ramGb: 16,
		javaInstalled: false,
		javaVersion: "",
		pythonVersion: "3.11.9",
		pythonOnPath: false,
		usbdkService: "stopped"
	}
};
var galaxy = {
	id: "galaxy-adb",
	label: "Galaxy S23 · ADB conflict",
	description: "Samsung handset with Google, Samsung, and a legacy ClockworkMod ADB interface all present.",
	drivers: healthyDrivers().map((driver) => {
		if (driver.id === "adb") return {
			...driver,
			status: "conflict",
			binding: "Android ADB Interface (ambiguous)"
		};
		if (driver.id === "samsung") return {
			...driver,
			status: "outdated",
			version: "1.7.23.0",
			date: "2021-03-02"
		};
		return driver;
	}),
	extraInterfaces: [{
		id: "adb-samsung",
		name: "Samsung Android ADB Interface",
		provider: "Samsung Electronics Co., Ltd.",
		version: "1.7.23.0",
		date: "2021-03-02",
		signature: "signed",
		kind: "adb"
	}, {
		id: "adb-koush",
		name: "ClockworkMod Android Interface",
		provider: "Koushik Dutta",
		version: "2.0",
		date: "2013-04-11",
		signature: "unsigned",
		kind: "adb"
	}],
	devices: [{
		id: "s23",
		mode: "adb",
		name: "Galaxy S23",
		model: "SM-S911U",
		manufacturer: "Samsung",
		androidVersion: "14",
		serial: "R5CW21ABCDE",
		bootloader: "locked",
		vid: "04E8",
		pid: "6860",
		comPort: "",
		stateLabel: "device"
	}],
	env: {
		...HEALTHY_ENV,
		computerName: "SAM-BENCH-03",
		usbdkService: "stopped"
	}
};
var redmi = {
	id: "redmi-preloader",
	label: "Redmi Note 12 · preloader",
	description: "MediaTek preloader grabbed by the inbox USB serial driver. Qualcomm and UsbDk are absent. Python is not on PATH.",
	drivers: healthyDrivers().map((driver) => {
		if (driver.id === "mtk-preloader") return {
			...driver,
			status: "conflict",
			version: "10.0.26100.1",
			provider: "Microsoft",
			date: "2026-10-01",
			signature: "invalid",
			inf: "usbser.inf",
			binding: "USB Serial Device (usbser.sys)"
		};
		if (driver.id === "qualcomm" || driver.id === "usbdk") return missingDriver(driver.id);
		return driver;
	}),
	extraInterfaces: [],
	devices: [{
		id: "redmi",
		mode: "mtk-preloader",
		name: "Redmi Note 12",
		model: "23021RAAEG",
		manufacturer: "Xiaomi",
		androidVersion: "14",
		serial: "MT6769-0E8D2000",
		bootloader: "unknown",
		vid: "0E8D",
		pid: "2000",
		comPort: "COM3",
		stateLabel: "preloader"
	}],
	env: {
		...HEALTHY_ENV,
		computerName: "MTK-BENCH-07",
		cpu: "AMD Ryzen 5 5600",
		ramGb: 16,
		pythonOnPath: false,
		usbdkService: "missing"
	}
};
var nothing = {
	id: "nothing-edl",
	label: "Nothing Phone (2) · EDL",
	description: "Qualcomm 9008 emergency mode on a station missing QDLoader, platform-tools, and elevation.",
	drivers: [
		missingDriver("adb"),
		missingDriver("fastboot"),
		installedDriver("mtk-vcom"),
		installedDriver("mtk-preloader"),
		{
			...installedDriver("qualcomm"),
			status: "conflict",
			version: "10.0.26100.1",
			provider: "Microsoft",
			date: "2026-02-01",
			signature: "invalid",
			inf: "usbser.inf",
			binding: "USB Serial Device (usbser.sys)"
		},
		missingDriver("samsung"),
		missingDriver("usbdk")
	],
	extraInterfaces: [],
	devices: [{
		id: "nothing2",
		mode: "edl",
		name: "Nothing Phone (2)",
		model: "A065",
		manufacturer: "Nothing",
		androidVersion: "14",
		serial: "QDLOADER9008",
		bootloader: "unknown",
		vid: "05C6",
		pid: "9008",
		comPort: "COM5",
		stateLabel: "qdloader"
	}],
	env: {
		...HEALTHY_ENV,
		computerName: "EDL-BENCH-02",
		os: "Windows 11 Home 24H2",
		build: "26100.1742",
		cpu: "AMD Ryzen 5 5600",
		ramGb: 16,
		pythonInstalled: false,
		pythonVersion: "",
		pythonOnPath: false,
		javaInstalled: false,
		javaVersion: "",
		platformToolsInstalled: false,
		platformToolsVersion: "",
		platformToolsOnPath: false,
		adbResponds: false,
		fastbootResponds: false,
		isAdmin: false,
		usbdkService: "missing"
	}
};
var SCENARIOS = {
	[pixel.id]: pixel,
	[shop.id]: shop,
	[galaxy.id]: galaxy,
	[redmi.id]: redmi,
	[nothing.id]: nothing
};
var SCENARIO_LIST = [
	pixel,
	shop,
	galaxy,
	redmi,
	nothing
].map((station) => ({
	id: station.id,
	label: station.label,
	blurb: station.description
}));
var DEFAULT_SCENARIO = redmi.id;
function createScenario(id) {
	const station = SCENARIOS[id];
	if (!station) throw new Error(`Unknown bench ${id}`);
	return clone$1(station);
}
var memory = /* @__PURE__ */ new Map();
var storage = createJSONStorage(() => typeof window === "undefined" ? {
	getItem: (key) => memory.get(key) ?? null,
	setItem: (key, value) => {
		memory.set(key, value);
	},
	removeItem: (key) => {
		memory.delete(key);
	}
} : window.localStorage);
var DEFAULT_SETTINGS = {
	theme: "carbon",
	autoUpdates: true,
	repository: "stable",
	backupDir: "D:\\ADHA\\Backups"
};
function uid() {
	return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}
function entry(kind, message) {
	return {
		id: uid(),
		at: (/* @__PURE__ */ new Date()).toISOString(),
		kind,
		message
	};
}
function withLogs(logs, items) {
	return [...items, ...logs].slice(0, 300);
}
var emptyConsoles = () => ({
	adb: [],
	fastboot: [],
	mtk: []
});
var useAuditor = create()(persist((set, get) => ({
	scenarioId: DEFAULT_SCENARIO,
	station: createScenario(DEFAULT_SCENARIO),
	logs: [entry("activity", "Loaded bench Redmi Note 12 · preloader")],
	view: "dashboard",
	settings: DEFAULT_SETTINGS,
	lastScan: null,
	consoles: emptyConsoles(),
	localBuilds: {},
	setView: (view) => set({ view }),
	selectScenario: (id) => {
		const station = createScenario(id);
		set((state) => ({
			scenarioId: id,
			station,
			consoles: emptyConsoles(),
			lastScan: null,
			logs: withLogs(state.logs, [entry("activity", `Loaded bench ${station.label}`)])
		}));
	},
	resetStation: () => {
		const station = createScenario(get().scenarioId);
		set((state) => ({
			station,
			consoles: emptyConsoles(),
			logs: withLogs(state.logs, [entry("activity", `Reset bench ${station.label}`)])
		}));
	},
	updateSettings: (patch) => set((state) => ({ settings: {
		...state.settings,
		...patch
	} })),
	clearLogs: () => set({ logs: [] }),
	recordScan: () => {
		const station = get().station;
		const result = evaluate(station);
		const lines = [
			"pnputil /enum-drivers: driver store enumerated",
			"driverquery /v: completed",
			"WMI Win32_PnPEntity: Android, MediaTek, and Qualcomm nodes matched",
			`Readiness ${result.score} · ${result.label}`
		];
		if (get().settings.autoUpdates) {
			const drift = station.drivers.filter((driver) => driver.status === "outdated" || driver.status === "missing").length;
			lines.push(drift === 0 ? "Catalog check: station matches the stable repository." : `Catalog check: ${drift} package${drift === 1 ? "" : "s"} differ from the stable repository.`);
		}
		set((state) => ({
			lastScan: (/* @__PURE__ */ new Date()).toISOString(),
			logs: withLogs(state.logs, lines.map((message) => entry("activity", message)))
		}));
	},
	fix: (fixId) => {
		const applied = applyFix(get().station, fixId);
		if (!applied) {
			set((state) => ({ logs: withLogs(state.logs, [entry("error", `No repair is registered for ${fixId}`)]) }));
			return "No repair matched that issue.";
		}
		commit(set, applied);
		return applied.message;
	},
	fixAll: () => {
		let station = get().station;
		const notes = [];
		for (let guard = 0; guard < 16; guard += 1) {
			const next = evaluate(station).conflicts[0];
			if (!next) break;
			const applied = applyFix(station, next.fixId);
			if (!applied) break;
			station = applied.station;
			notes.push(applied.message);
		}
		if (notes.length === 0) return "Nothing to repair.";
		set((state) => ({
			station,
			logs: withLogs(state.logs, notes.map((message) => entry("install", message)))
		}));
		return `Applied ${notes.length} repair${notes.length === 1 ? "" : "s"}.`;
	},
	buildLocal: (id) => {
		const path = localPackagePath(id);
		const fixId = {
			mediatek: "install-mediatek",
			qualcomm: "install-qualcomm",
			samsung: "install-samsung",
			usbdk: "install-usbdk"
		}[id];
		const label = {
			mediatek: "MediaTek",
			qualcomm: "Qualcomm",
			samsung: "Samsung",
			usbdk: "UsbDk"
		}[id];
		const applied = applyFix(get().station, fixId);
		const message = `Built local ${label} package at ${path}`;
		set((state) => ({
			station: applied?.station ?? state.station,
			settings: {
				...state.settings,
				repository: "local"
			},
			localBuilds: {
				...state.localBuilds,
				[id]: {
					at: (/* @__PURE__ */ new Date()).toISOString(),
					path
				}
			},
			logs: withLogs(state.logs, [entry("install", applied ? `${message}. ${applied.message}` : message)])
		}));
		return message;
	},
	applyResult: (result) => {
		set((state) => ({
			station: result.station,
			logs: withLogs(state.logs, [entry(result.kind, result.log)])
		}));
	},
	pushConsole: (channel, line) => set((state) => ({ consoles: {
		...state.consoles,
		[channel]: [...state.consoles[channel], line].slice(-400)
	} })),
	clearConsole: (channel) => set((state) => ({ consoles: {
		...state.consoles,
		[channel]: []
	} }))
}), {
	name: "adha-pro",
	storage,
	partialize: (state) => ({
		scenarioId: state.scenarioId,
		station: state.station,
		logs: state.logs,
		view: state.view,
		settings: state.settings,
		lastScan: state.lastScan,
		consoles: state.consoles,
		localBuilds: state.localBuilds
	})
}));
function commit(set, applied) {
	set((state) => ({
		station: applied.station,
		logs: withLogs(state.logs, [entry(applied.kind, applied.message)])
	}));
}
function Audit({ onScan }) {
	const station = useAuditor((state) => state.station);
	const [filter, setFilter] = (0, import_react.useState)("all");
	const [open, setOpen] = (0, import_react.useState)(null);
	const visible = [...station.drivers.map((driver) => ({
		key: driver.id,
		name: driver.name,
		version: driver.version,
		provider: driver.provider,
		date: driver.date,
		signature: driver.signature,
		status: driver.status,
		binding: driver.binding,
		inf: driver.inf,
		problem: driver.status !== "installed" || driver.signature !== "signed"
	})), ...station.extraInterfaces.map((item) => ({
		key: item.id,
		name: item.name,
		version: item.version,
		provider: item.provider,
		date: item.date,
		signature: item.signature,
		status: "extra",
		binding: "Additional interface",
		inf: "—",
		problem: true
	}))].filter((row) => {
		if (filter === "problems") return row.problem;
		if (filter === "unsigned") return row.signature === "unsigned" || row.signature === "invalid";
		return true;
	});
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
			title: "Driver audit",
			hint: "The Windows build reads pnputil, driverquery, and WMI. This bench shows the same fields from the loaded station."
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
			className: "mb-4 flex flex-wrap gap-2",
			children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
				type: "button",
				className: "btn btn-primary",
				onClick: onScan,
				children: "Run audit"
			}), [
				["all", "All"],
				["problems", "Problems"],
				["unsigned", "Unsigned"]
			].map(([id, label]) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
				type: "button",
				className: filter === id ? "btn btn-primary" : "btn btn-secondary",
				onClick: () => setFilter(id),
				children: label
			}, id))]
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
			className: "panel",
			children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
				className: "table-wrap",
				children: /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("table", {
					className: "data",
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("thead", { children: /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("tr", { children: [
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("th", { children: "Driver" }),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("th", { children: "Version" }),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("th", { children: "Provider" }),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("th", { children: "Date" }),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("th", { children: "Signature" }),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("th", { children: "Status" })
					] }) }), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("tbody", { children: visible.map((row) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)(import_react.Fragment, { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("tr", {
						onClick: () => setOpen(open === row.key ? null : row.key),
						children: [
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("td", { children: row.name }),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("td", {
								className: "font-mono text-xs",
								children: row.version
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("td", { children: row.provider }),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("td", {
								className: "whitespace-nowrap",
								children: row.date
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("td", { children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)(SignaturePill, { signature: row.signature }) }),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("td", { children: row.status === "extra" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: "pill pill-warn",
								children: "Extra interface"
							}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)(StatusPill, { status: row.status }) })
						]
					}), open === row.key ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("tr", { children: /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("td", {
						colSpan: 6,
						className: "text-xs text-muted",
						children: [
							"Binding ",
							row.binding,
							" · INF ",
							row.inf
						]
					}) }) : null] }, row.key)) })]
				})
			}), visible.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "mt-3 text-sm text-muted",
				children: "Nothing in this filter."
			}) : null]
		})
	] });
}
function SignaturePill({ signature }) {
	if (signature === "signed") return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
		className: "pill pill-ok",
		children: "Signed"
	});
	if (signature === "unsigned") return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
		className: "pill pill-warn",
		children: "Unsigned"
	});
	if (signature === "invalid") return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
		className: "pill pill-bad",
		children: "Invalid"
	});
	return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
		className: "pill",
		children: "—"
	});
}
function Dashboard() {
	const station = useAuditor((state) => state.station);
	const lastScan = useAuditor((state) => state.lastScan);
	const fix = useAuditor((state) => state.fix);
	const result = evaluate(station);
	const checks = readinessChecks(station);
	const device = station.devices[0];
	const tone = result.score >= 90 ? "tone-ok" : result.score >= 50 ? "tone-warn" : "tone-bad";
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "flex flex-col gap-4",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
				className: "grid gap-4 lg:grid-cols-[240px_minmax(0,1fr)]",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
					className: "panel flex flex-col items-center text-center",
					children: [
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ScoreRing, { score: result.score }),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
							className: `mt-3 text-base font-medium ${tone}`,
							children: result.label
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
							className: "mt-1 text-xs text-muted",
							children: "90 flash ready · 75 minor · 50 driver problems"
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
							className: "mt-3 text-xs text-subtle",
							children: lastScan ? `Scanned ${format(new Date(lastScan), "MMM d, HH:mm:ss")}` : "Not scanned yet"
						})
					]
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
					className: "grid gap-3 sm:grid-cols-2 xl:grid-cols-3",
					children: station.drivers.map((driver) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("article", {
						className: "panel flex flex-col gap-2",
						children: [
							/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
								className: "flex items-start justify-between gap-2",
								children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
									className: "text-sm font-medium",
									children: driver.name
								}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)(StatusPill, { status: driver.status })]
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("p", {
								className: "text-xs text-muted",
								children: [
									driver.version,
									" · ",
									driver.provider
								]
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
								className: "text-xs text-subtle",
								children: driver.binding
							}),
							driver.id === "mtk-vcom" || driver.id === "mtk-preloader" ? vcomReady(station) ? null : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
								type: "button",
								className: "btn btn-secondary mt-1",
								onClick: () => toast(fix("install-vcom")),
								children: "Install VCOM"
							}) : null
						]
					}, driver.id))
				})]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
				className: "grid gap-4 lg:grid-cols-2",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
					className: "panel",
					children: [
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
							className: "text-sm font-medium",
							children: "Connected device"
						}),
						device ? /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("dl", {
							className: "mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm",
							children: [
								/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("dt", {
									className: "text-xs text-muted",
									children: "Name"
								}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("dd", { children: device.name })] }),
								/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("dt", {
									className: "text-xs text-muted",
									children: "Mode"
								}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("dd", {
									className: "capitalize",
									children: device.mode
								})] }),
								/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("dt", {
									className: "text-xs text-muted",
									children: "Serial"
								}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("dd", {
									className: "font-mono text-xs",
									children: device.serial
								})] }),
								/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("dt", {
									className: "text-xs text-muted",
									children: "VID / PID"
								}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("dd", {
									className: "font-mono text-xs",
									children: [
										device.vid,
										":",
										device.pid,
										device.comPort ? ` · ${device.comPort}` : ""
									]
								})] })
							]
						}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
							className: "mt-3 text-sm text-muted",
							children: "No handset on the bus."
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("p", {
							className: "mt-4 text-xs text-subtle",
							children: [
								station.env.computerName,
								" · ",
								station.env.os,
								" · ",
								station.env.cpu,
								" · ",
								station.env.ramGb,
								" GB",
								station.env.isAdmin ? " · Administrator" : " · Standard user"
							]
						})
					]
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
					className: "panel",
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
						className: "text-sm font-medium",
						children: "Conflicts"
					}), result.conflicts.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
						className: "mt-3 text-sm text-muted",
						children: "No conflicts on this bench."
					}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
						className: "mt-3 flex flex-col gap-3",
						children: result.conflicts.slice(0, 4).map((conflict) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", {
							className: "flex flex-col gap-2 border-t border-border pt-3 first:border-t-0 first:pt-0",
							children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
								className: "text-sm",
								children: conflict.title
							}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
								type: "button",
								className: "btn btn-secondary",
								onClick: () => toast(fix(conflict.fixId)),
								children: "Fix"
							}) })]
						}, conflict.id))
					})]
				})]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
					className: "text-sm font-medium",
					children: "Troubleshooting"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
					className: "mt-3 grid gap-4 lg:grid-cols-2",
					children: result.advice.slice(0, 2).map((item) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("article", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h3", {
						className: "text-sm font-medium",
						children: item.problem
					}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
						className: "mt-2 list-disc pl-4 text-sm text-muted",
						children: item.likelyCauses.slice(0, 3).map((cause) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("li", { children: cause }, cause))
					})] }, item.id))
				})]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
						className: "text-sm font-medium",
						children: "Readiness"
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
						className: "mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-3",
						children: checks.map((check) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", {
							className: "flex items-start gap-2 text-sm",
							children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: check.ok ? "tone-ok check-dot mt-1.5" : "tone-bad check-dot mt-1.5",
								"aria-hidden": true
							}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("span", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: "block",
								children: check.label
							}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: "block text-xs text-muted",
								children: check.detail
							})] })]
						}, check.id))
					}),
					result.factors.length > 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("details", {
						className: "mt-4 text-sm",
						children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("summary", {
							className: "cursor-pointer text-muted",
							children: "Score deductions"
						}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
							className: "mt-2 font-mono text-xs text-muted",
							children: result.factors.map((factor) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", { children: [
								factor.delta,
								" · ",
								factor.label
							] }, factor.label))
						})]
					}) : null
				]
			})
		]
	});
}
function vcomReady(station) {
	return station.drivers.filter((driver) => driver.id === "mtk-vcom" || driver.id === "mtk-preloader").every((driver) => driver.status === "installed" && driver.signature === "signed");
}
var MODE = {
	adb: "Android normal mode",
	fastboot: "Fastboot",
	"mtk-preloader": "MediaTek preloader",
	edl: "Qualcomm EDL (QDLoader 9008)"
};
function Devices({ onScan }) {
	const devices = useAuditor((state) => state.station.devices);
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
			title: "Devices",
			hint: "ADB, Fastboot, MediaTek preloader, and Qualcomm EDL are matched from USB VID/PID and the tool that answers."
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "mb-4",
			children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
				type: "button",
				className: "btn btn-primary",
				onClick: onScan,
				children: "Scan USB"
			})
		}),
		devices.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("section", {
			className: "panel",
			children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "text-sm text-muted",
				children: "No Android, preloader, or QDLoader device is on the bus."
			})
		}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "grid gap-4",
			children: devices.map((device) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("article", {
				className: "panel",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
					className: "flex flex-wrap items-start justify-between gap-3",
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
						className: "text-lg font-medium",
						children: device.name
					}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
						className: "text-sm text-muted",
						children: MODE[device.mode] ?? device.mode
					})] }), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
						className: "pill",
						children: device.stateLabel || device.mode
					})]
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("dl", {
					className: "mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-sm",
					children: [
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "Model",
							value: device.model
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "Manufacturer",
							value: device.manufacturer
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "Android",
							value: device.androidVersion
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "Serial",
							value: device.serial,
							mono: true
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "Bootloader",
							value: device.bootloader
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "VID / PID",
							value: `${device.vid}:${device.pid}`,
							mono: true
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Field, {
							label: "COM port",
							value: device.comPort || "—",
							mono: true
						})
					]
				})]
			}, device.id))
		})
	] });
}
function Field({ label, value, mono }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("dt", {
		className: "text-xs text-muted",
		children: label
	}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("dd", {
		className: mono ? "font-mono text-xs" : void 0,
		children: value
	})] });
}
var STEPS = [
	"Resolving catalog",
	"Checking signature",
	"Staging package",
	"Installing",
	"Binding devices",
	"Verifying"
];
function Installer() {
	const station = useAuditor((state) => state.station);
	const fix = useAuditor((state) => state.fix);
	const buildLocal = useAuditor((state) => state.buildLocal);
	const localBuilds = useAuditor((state) => state.localBuilds);
	const [job, setJob] = (0, import_react.useState)(null);
	const [note, setNote] = (0, import_react.useState)(null);
	async function install(name, fixId) {
		if (job) return;
		const message = fix(fixId);
		if (message === "No repair matched that issue.") {
			toast(message);
			return;
		}
		setNote(message);
		for (let step = 0; step < STEPS.length; step += 1) {
			setJob({
				name,
				step
			});
			await wait$2(180);
		}
		setJob(null);
		toast(message);
	}
	function build(id, name) {
		if (job) return;
		const message = buildLocal(id);
		downloadLocalPackage(id);
		setNote(`${name}: ${message}`);
		toast(message);
	}
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
			title: "Installer",
			hint: "Build local writes MediaTek, Qualcomm, Samsung, and UsbDk into D:\\\\ADHA\\\\driver-repository and installs them. The download is that package as a zip."
		}),
		job ? /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
			className: "panel mb-4",
			children: [
				/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
					className: "text-sm font-medium",
					children: job.name
				}),
				/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
					className: "mt-1 text-sm text-muted",
					children: STEPS[job.step]
				}),
				/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
					className: "mt-3 h-1.5 overflow-hidden rounded-full bg-elevated",
					children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
						className: "h-full bg-fg",
						style: { width: `${(job.step + 1) / STEPS.length * 100}%` }
					})
				})
			]
		}) : null,
		note && !job ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
			className: "mb-4 text-sm text-muted",
			children: note
		}) : null,
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "grid gap-3 lg:grid-cols-2",
			children: PACKAGES.map((pkg) => {
				const ready = packageReady(station, pkg.id);
				const local = isLocalPackage(pkg.id);
				const built = isLocalPackage(pkg.id) ? localBuilds[pkg.id] : void 0;
				return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("article", {
					className: "panel flex flex-col gap-3",
					children: [
						/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
							className: "flex items-start justify-between gap-3",
							children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
								className: "text-base font-medium",
								children: pkg.name
							}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: ready ? "pill pill-ok" : "pill pill-warn",
								children: ready ? "Ready" : built ? "Local" : "Needed"
							})]
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
							className: "text-sm text-muted",
							children: pkg.summary
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
							className: "text-sm text-muted",
							children: pkg.includes.map((item) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("li", { children: item }, item))
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
							className: "flex flex-wrap gap-2",
							children: [local ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
								type: "button",
								className: "btn btn-secondary",
								disabled: Boolean(job),
								onClick: () => build(pkg.id, pkg.name),
								children: built ? "Rebuild local" : "Build local"
							}) : null, /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
								type: "button",
								className: "btn btn-primary",
								disabled: Boolean(job) || ready,
								onClick: () => void install(pkg.name, pkg.fixId),
								children: ready ? "Installed" : "Install"
							})]
						}),
						built ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
							className: "font-mono text-xs text-subtle",
							children: built.path
						}) : null
					]
				}, pkg.id);
			})
		})
	] });
}
function wait$2(ms) {
	return new Promise((resolve) => setTimeout(resolve, ms));
}
function ConfirmDialog({ open, title, body, confirmLabel, onConfirm, onOpenChange }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsx)(AlertDialog, {
		open,
		onOpenChange,
		children: /* @__PURE__ */ (0, import_jsx_runtime.jsxs)(AlertDialogPortal, { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(AlertDialogOverlay, { className: "dialog-overlay" }), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)(AlertDialogContent, {
			className: "dialog-content",
			children: [
				/* @__PURE__ */ (0, import_jsx_runtime.jsx)(AlertDialogTitle, {
					className: "text-lg font-medium",
					children: title
				}),
				/* @__PURE__ */ (0, import_jsx_runtime.jsx)(AlertDialogDescription, {
					className: "mt-2 text-sm leading-relaxed text-muted",
					children: body
				}),
				/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
					className: "mt-5 flex flex-wrap justify-end gap-2",
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(AlertDialogCancel, {
						className: "btn btn-secondary",
						children: "Cancel"
					}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)(AlertDialogAction, {
						className: "btn btn-danger",
						onClick: onConfirm,
						children: confirmLabel
					})]
				})
			]
		})] })
	});
}
function Repair() {
	const station = useAuditor((state) => state.station);
	const fix = useAuditor((state) => state.fix);
	const fixAll = useAuditor((state) => state.fixAll);
	const [open, setOpen] = (0, import_react.useState)(false);
	const result = evaluate(station);
	const env = station.env;
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
			title: "Repair",
			hint: "Each warning has a fix. Path repairs add Python, ADB, and Fastboot. Service repair starts UsbDk. Nothing here talks to a real phone."
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "mb-4 flex flex-wrap gap-2",
			children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
				type: "button",
				className: "btn btn-primary",
				onClick: () => setOpen(true),
				disabled: result.conflicts.length === 0,
				children: "Fix all"
			})
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "flex flex-col gap-3",
			children: result.conflicts.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("section", {
				className: "panel",
				children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
					className: "text-sm text-muted",
					children: "No conflicts on this bench."
				})
			}) : result.conflicts.map((conflict) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("article", {
				className: "panel",
				children: /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
					className: "flex flex-wrap items-start justify-between gap-3",
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
						className: "min-w-0 flex-1",
						children: [
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
								className: "text-xs font-medium uppercase tracking-wide text-subtle",
								children: conflict.severity === "critical" ? "Critical" : "Warning"
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
								className: "mt-1 text-sm font-medium",
								children: conflict.title
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
								className: "mt-1 text-sm text-muted",
								children: conflict.detail
							})
						]
					}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
						type: "button",
						className: "btn btn-secondary",
						onClick: () => toast(fix(conflict.fixId)),
						children: "Fix"
					})]
				})
			}, conflict.id))
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
			className: "panel mt-4",
			children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
				className: "text-sm font-medium",
				children: "PATH and services"
			}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("ul", {
				className: "mt-3 flex flex-col gap-3",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PathRow, {
						label: "Python",
						ok: env.pythonInstalled && env.pythonOnPath,
						detail: env.pythonInstalled ? env.pythonVersion || "Installed" : "Missing",
						action: env.pythonInstalled ? "Add to PATH" : "Install Python",
						onFix: () => toast(fix(env.pythonInstalled ? "fix-python-path" : "fix-python-install"))
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PathRow, {
						label: "ADB",
						ok: env.platformToolsInstalled && env.platformToolsOnPath && env.adbResponds,
						detail: env.platformToolsInstalled ? env.platformToolsVersion : "platform-tools missing",
						action: "Repair PATH",
						onFix: () => toast(fix("fix-platform-tools"))
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PathRow, {
						label: "Fastboot",
						ok: env.platformToolsInstalled && env.platformToolsOnPath && env.fastbootResponds,
						detail: env.fastbootResponds ? "Responds" : "No response",
						action: "Repair PATH",
						onFix: () => toast(fix("fix-platform-tools"))
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PathRow, {
						label: "UsbDk service",
						ok: env.usbdkService === "running",
						detail: env.usbdkService,
						action: env.usbdkService === "missing" ? "Install UsbDk" : "Start service",
						onFix: () => toast(fix(env.usbdkService === "missing" ? "fix-usbdk" : "fix-usbdk-service"))
					})
				]
			})]
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConfirmDialog, {
			open,
			title: "Apply every recommended repair?",
			body: "This rebinds drivers and repairs PATH on the simulated bench. It does not change a real Windows PC.",
			confirmLabel: "Repair bench",
			onConfirm: () => {
				toast(fixAll());
				setOpen(false);
			},
			onOpenChange: setOpen
		})
	] });
}
function PathRow({ label, ok, detail, action, onFix }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", {
		className: "flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3 first:border-t-0 first:pt-0",
		children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
			className: "text-sm font-medium",
			children: label
		}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("p", {
			className: "text-xs text-muted",
			children: [
				ok ? "OK" : "Needs repair",
				" · ",
				detail
			]
		})] }), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
			type: "button",
			className: "btn btn-secondary",
			disabled: ok,
			onClick: onFix,
			children: ok ? "OK" : action
		})]
	});
}
function buildReport(station, evaluation, logs, settings, generatedAt) {
	const ids = [...new Set(evaluation.conflicts.map((conflict) => conflict.fixId))];
	return {
		product: "Android Driver Health Auditor Pro",
		generatedAt,
		bench: station.label,
		description: station.description,
		computer: station.env,
		readiness: {
			score: evaluation.score,
			label: evaluation.label,
			factors: evaluation.factors
		},
		drivers: station.drivers,
		interfaces: station.extraInterfaces,
		devices: station.devices,
		conflicts: evaluation.conflicts,
		advice: evaluation.advice,
		checks: readinessChecks(station),
		recommendedFixes: ids.map((id) => ({
			id,
			label: FIX_LABELS[id] ?? id
		})),
		recentLogs: logs.slice(0, 20),
		settings: {
			backupDir: settings.backupDir,
			repository: settings.repository
		}
	};
}
function reportToJson(model) {
	return JSON.stringify(model, null, 2);
}
function esc(value) {
	return value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll("\"", "&quot;").replaceAll("'", "&#39;");
}
function reportToHtml(model) {
	const rows = (cells) => `<tr>${cells.map((cell) => `<td>${esc(cell)}</td>`).join("")}</tr>`;
	const drivers = model.drivers.map((driver) => rows([
		driver.name,
		driver.version,
		driver.provider,
		driver.date,
		driver.signature,
		driver.status,
		driver.binding
	])).join("");
	const conflicts = model.conflicts.map((conflict) => `<li><strong>${esc(conflict.title)}</strong> ${esc(conflict.detail)}</li>`).join("");
	const fixes = model.recommendedFixes.map((fix) => `<li>${esc(fix.label)}</li>`).join("");
	const advice = model.advice.map((item) => `<section><h3>${esc(item.problem)}</h3><p>Likely causes</p><ul>${item.likelyCauses.map((cause) => `<li>${esc(cause)}</li>`).join("")}</ul><p>Steps</p><ol>${item.steps.map((step) => `<li>${esc(step)}</li>`).join("")}</ol></section>`).join("");
	const devices = model.devices.map((device) => rows([
		device.mode,
		device.name,
		device.model,
		device.manufacturer,
		device.androidVersion,
		device.serial,
		device.bootloader,
		device.vid,
		device.pid,
		device.comPort || "—"
	])).join("");
	const pc = model.computer;
	return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>${esc(model.product)} report</title>
<style>
  body { font-family: "Segoe UI", sans-serif; color: #1a1d21; margin: 32px; line-height: 1.45; }
  h1 { font-size: 22px; font-weight: 600; margin: 0 0 4px; }
  h2 { font-size: 16px; margin: 28px 0 8px; }
  p, li { font-size: 14px; }
  .meta { color: #556068; font-size: 13px; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; }
  th, td { border-bottom: 1px solid #d8dce1; text-align: left; padding: 6px 8px; vertical-align: top; }
  th { color: #556068; font-weight: 600; }
</style>
</head>
<body>
  <h1>${esc(model.product)}</h1>
  <p class="meta">${esc(model.bench)} · ${esc(model.generatedAt)}</p>
  <p>${esc(model.description)}</p>
  <h2>Readiness ${model.readiness.score} · ${esc(model.readiness.label)}</h2>
  <ul>${model.readiness.factors.map((factor) => `<li>${esc(factor.label)} (${factor.delta})</li>`).join("") || "<li>No deductions.</li>"}</ul>
  <h2>PC</h2>
  <p>${esc(pc.computerName)} · ${esc(pc.os)} build ${esc(pc.build)} · ${esc(pc.cpu)} · ${pc.ramGb} GB · ${pc.isAdmin ? "Administrator" : "Standard user"}</p>
  <h2>Devices</h2>
  <table><thead><tr><th>Mode</th><th>Name</th><th>Model</th><th>OEM</th><th>Android</th><th>Serial</th><th>Bootloader</th><th>VID</th><th>PID</th><th>COM</th></tr></thead><tbody>${devices || `<tr><td colspan="10">None</td></tr>`}</tbody></table>
  <h2>Drivers</h2>
  <table><thead><tr><th>Name</th><th>Version</th><th>Provider</th><th>Date</th><th>Signature</th><th>Status</th><th>Binding</th></tr></thead><tbody>${drivers}</tbody></table>
  <h2>Conflicts</h2>
  <ul>${conflicts || "<li>None</li>"}</ul>
  <h2>Recommended fixes</h2>
  <ul>${fixes || "<li>None</li>"}</ul>
  <h2>Troubleshooting</h2>
  ${advice}
  <p class="meta">Repository ${esc(model.settings.repository)} · Backup ${esc(model.settings.backupDir)}</p>
</body>
</html>`;
}
function Reports() {
	const station = useAuditor((state) => state.station);
	const logs = useAuditor((state) => state.logs);
	const settings = useAuditor((state) => state.settings);
	const model = buildReport(station, evaluate(station), logs, settings, format(/* @__PURE__ */ new Date(), "yyyy-MM-dd HH:mm:ss"));
	function save(kind) {
		const stamp = format(/* @__PURE__ */ new Date(), "yyyyMMdd-HHmmss");
		if (kind === "json") {
			download(`adha-report-${stamp}.json`, reportToJson(model), "application/json");
			return;
		}
		download(`adha-report-${stamp}.html`, reportToHtml(model), "text/html");
	}
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "no-print",
		children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
			title: "Reports",
			hint: "JSON and HTML download immediately. Print saves a PDF from the browser dialog. The report includes the PC, drivers, devices, conflicts, and recommended fixes."
		}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
			className: "mb-4 flex flex-wrap gap-2",
			children: [
				/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("button", {
					type: "button",
					className: "btn btn-primary",
					onClick: () => save("json"),
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Download, {
						className: "size-4",
						"aria-hidden": true
					}), "JSON"]
				}),
				/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("button", {
					type: "button",
					className: "btn btn-secondary",
					onClick: () => save("html"),
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Download, {
						className: "size-4",
						"aria-hidden": true
					}), "HTML"]
				}),
				/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("button", {
					type: "button",
					className: "btn btn-secondary",
					onClick: () => window.print(),
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Printer, {
						className: "size-4",
						"aria-hidden": true
					}), "Print / PDF"]
				})
			]
		})]
	}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("article", {
		className: "panel",
		id: "report-sheet",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
				className: "text-lg font-medium",
				children: "Android Driver Health Auditor Pro"
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("p", {
				className: "mt-1 text-sm text-muted",
				children: [
					model.bench,
					" · ",
					model.generatedAt
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "mt-3 text-sm",
				children: model.description
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("p", {
				className: "mt-4 text-base font-medium",
				children: [
					"Readiness ",
					model.readiness.score,
					" · ",
					model.readiness.label
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("p", {
				className: "mt-2 text-sm text-muted",
				children: [
					model.computer.computerName,
					" · ",
					model.computer.os,
					" · ",
					model.computer.cpu,
					" · ",
					model.computer.ramGb,
					" GB ·",
					" ",
					model.computer.isAdmin ? "Administrator" : "Standard user"
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h3", {
				className: "mt-5 text-sm font-medium",
				children: "Devices"
			}),
			model.devices.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "mt-2 text-sm text-muted",
				children: "None on the bus."
			}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
				className: "mt-2 text-sm",
				children: model.devices.map((device) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", { children: [
					device.name,
					" · ",
					device.mode,
					" · ",
					device.serial,
					" · ",
					device.vid,
					":",
					device.pid,
					device.comPort ? ` · ${device.comPort}` : "",
					" · bootloader ",
					device.bootloader
				] }, device.id))
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h3", {
				className: "mt-5 text-sm font-medium",
				children: "Drivers"
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
				className: "mt-2 text-sm",
				children: model.drivers.map((driver) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", { children: [
					driver.name,
					" · ",
					driver.status,
					" · ",
					driver.version,
					" · ",
					driver.provider,
					" · ",
					driver.signature,
					" · ",
					driver.binding
				] }, driver.id))
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h3", {
				className: "mt-5 text-sm font-medium",
				children: "Conflicts"
			}),
			model.conflicts.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "mt-2 text-sm text-muted",
				children: "None."
			}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
				className: "mt-2 list-disc pl-4 text-sm",
				children: model.conflicts.map((conflict) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("li", { children: conflict.title }, conflict.id))
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h3", {
				className: "mt-5 text-sm font-medium",
				children: "Recommended fixes"
			}),
			model.recommendedFixes.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "mt-2 text-sm text-muted",
				children: "None."
			}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
				className: "mt-2 list-disc pl-4 text-sm",
				children: model.recommendedFixes.map((fix) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("li", { children: fix.label }, fix.id))
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h3", {
				className: "mt-5 text-sm font-medium",
				children: "Troubleshooting"
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
				className: "mt-2 flex flex-col gap-3",
				children: model.advice.map((item) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
					className: "text-sm font-medium",
					children: item.problem
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ol", {
					className: "mt-1 list-decimal pl-4 text-sm text-muted",
					children: item.steps.map((step) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("li", { children: step }, step))
				})] }, item.id))
			})
		]
	})] });
}
function download(filename, content, type) {
	const blob = new Blob([content], { type });
	const url = URL.createObjectURL(blob);
	const link = document.createElement("a");
	link.href = url;
	link.download = filename;
	link.click();
	URL.revokeObjectURL(url);
}
var THEMES = [
	{
		id: "carbon",
		label: "Carbon",
		detail: "Dark bench"
	},
	{
		id: "paper",
		label: "Paper",
		detail: "Light settings"
	},
	{
		id: "contrast",
		label: "Contrast",
		detail: "High contrast"
	}
];
function SettingsView() {
	const settings = useAuditor((state) => state.settings);
	const updateSettings = useAuditor((state) => state.updateSettings);
	const resetStation = useAuditor((state) => state.resetStation);
	const clearLogs = useAuditor((state) => state.clearLogs);
	const [resetOpen, setResetOpen] = (0, import_react.useState)(false);
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "flex flex-col gap-4",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
				title: "Settings",
				hint: "Theme, catalog channel, and the backup folder used by MTK dump paths. The Windows project is a separate download."
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
					className: "text-sm font-medium",
					children: "Theme"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
					className: "mt-3 flex flex-wrap gap-2",
					children: THEMES.map((theme) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
						type: "button",
						className: settings.theme === theme.id ? "btn btn-primary" : "btn btn-secondary",
						onClick: () => updateSettings({ theme: theme.id }),
						children: theme.label
					}, theme.id))
				})]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel flex items-center justify-between gap-4",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
					className: "text-sm font-medium",
					children: "Catalog check on scan"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
					className: "text-sm text-muted",
					children: "Notes how many packages differ from the stable repository. Nothing is downloaded."
				})] }), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("button", {
					type: "button",
					role: "switch",
					"aria-checked": settings.autoUpdates,
					className: settings.autoUpdates ? "switch switch-on" : "switch",
					onClick: () => updateSettings({ autoUpdates: !settings.autoUpdates }),
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", { className: "switch-knob" }), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
						className: "sr-only",
						children: "Catalog check"
					})]
				})]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel grid gap-4 sm:grid-cols-2",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("label", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
					className: "lbl",
					children: "Driver repository"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("input", {
					className: "field",
					value: settings.repository,
					onChange: (event) => updateSettings({ repository: event.target.value })
				})] }), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("label", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
					className: "lbl",
					children: "Backup directory"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("input", {
					className: "field",
					value: settings.backupDir,
					onChange: (event) => updateSettings({ backupDir: event.target.value })
				})] })]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
						className: "text-sm font-medium",
						children: "This bench"
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
						className: "mt-1 text-sm text-muted",
						children: "Profiles are simulated stations. Switching or resetting throws away repairs made in the preview. It does not touch Windows or a phone."
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
						className: "mt-3 flex flex-wrap gap-2",
						children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
							type: "button",
							className: "btn btn-secondary",
							onClick: () => setResetOpen(true),
							children: "Reset bench"
						}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
							type: "button",
							className: "btn btn-ghost",
							onClick: () => {
								clearLogs();
								toast("Activity log cleared");
							},
							children: "Clear log"
						})]
					})
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
						className: "text-sm font-medium",
						children: "Windows desktop project"
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
						className: "mt-1 text-sm text-muted",
						children: "Python 3.12 and CustomTkinter. The download includes local MediaTek, Qualcomm, and Samsung INF packages, plus the UsbDk 1.0.22 MSI. On Windows it copies them into %LOCALAPPDATA%\\ADHA\\driver-repository and installs them."
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("a", {
						className: "btn btn-primary mt-3",
						href: "/adha-windows.zip",
						download: true,
						children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Download, {
							className: "size-4",
							"aria-hidden": true
						}), "Download project"]
					})
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConfirmDialog, {
				open: resetOpen,
				title: "Reset this bench?",
				body: "Repairs, flashed flags, and tool output for this profile go back to the original station.",
				confirmLabel: "Reset",
				onConfirm: () => {
					resetStation();
					setResetOpen(false);
					toast("Bench reset");
				},
				onOpenChange: setResetOpen
			})
		]
	});
}
function Activity() {
	const logs = useAuditor((state) => state.logs);
	const [kind, setKind] = (0, import_react.useState)("all");
	const rows = logs.filter((log) => kind === "all" || log.kind === kind);
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
			title: "Activity",
			hint: "Activity, errors, and driver installs stay in this browser. The Windows build stores the same kinds of rows in SQLite."
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
			className: "mb-4 flex flex-wrap gap-2",
			children: [
				"all",
				"activity",
				"install",
				"error"
			].map((id) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
				type: "button",
				className: kind === id ? "btn btn-primary" : "btn btn-secondary",
				onClick: () => setKind(id),
				children: id === "all" ? "All" : id === "activity" ? "Activity" : id === "install" ? "Installs" : "Errors"
			}, id))
		}),
		/* @__PURE__ */ (0, import_jsx_runtime.jsx)("section", {
			className: "panel",
			children: rows.length === 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "text-sm text-muted",
				children: "No rows in this filter."
			}) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
				className: "flex flex-col",
				children: rows.map((log) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", {
					className: "grid gap-1 border-t border-border py-3 first:border-t-0 sm:grid-cols-[160px_90px_minmax(0,1fr)] sm:items-baseline",
					children: [
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("time", {
							className: "font-mono text-xs text-subtle",
							dateTime: log.at,
							children: format(new Date(log.at), "MMM d, HH:mm:ss")
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
							className: "text-xs text-muted",
							children: log.kind
						}),
						/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
							className: "text-sm",
							children: log.message
						})
					]
				}, log.id))
			})
		})
	] });
}
function clone(station) {
	return structuredClone(station);
}
function toolsMissing(station) {
	if (!station.env.platformToolsInstalled) return "'adb' is not recognized as an internal or external command.";
	if (!station.env.platformToolsOnPath) return "adb is installed but not on PATH. Add the platform-tools folder, then open a new terminal.";
	return null;
}
function adbDevice(station) {
	return station.devices.find((device) => device.mode === "adb");
}
function fastbootDevice(station) {
	return station.devices.find((device) => device.mode === "fastboot");
}
function mtkDevice(station) {
	return station.devices.find((device) => device.mode === "mtk-preloader");
}
function executeAdb(station, action) {
	const next = clone(station);
	const blocked = toolsMissing(next);
	if (blocked || !next.env.adbResponds) {
		const line = blocked ?? "error: protocol fault, ADB server did not respond";
		return {
			ok: false,
			lines: [`$ adb`, line],
			station: next,
			log: line,
			kind: "error"
		};
	}
	const device = adbDevice(next);
	const serial = device?.serial ?? "";
	if (action === "start") return {
		ok: true,
		station: next,
		kind: "activity",
		log: "ADB server started",
		lines: [
			"$ adb start-server",
			"Android Debug Bridge version 1.0.41",
			`Version ${next.env.platformToolsVersion}-adha`,
			"* daemon not running; starting now at tcp:5037",
			"* daemon started successfully"
		]
	};
	if (action === "kill") return {
		ok: true,
		station: next,
		kind: "activity",
		log: "ADB server stopped",
		lines: ["$ adb kill-server", "* server stopped *"]
	};
	if (!device) return {
		ok: false,
		station: next,
		kind: "error",
		log: "ADB found no device",
		lines: [
			"$ adb devices",
			"List of devices attached",
			"",
			"error: no devices/emulators found"
		]
	};
	if (action === "reconnect") return {
		ok: true,
		station: next,
		kind: "activity",
		log: `Reconnected ${serial}`,
		lines: [
			"$ adb reconnect",
			"disconnected all",
			`reconnected ${serial}`
		]
	};
	if (action === "reboot") {
		device.stateLabel = "device";
		return {
			ok: true,
			station: next,
			kind: "activity",
			log: `Reboot sent to ${serial}`,
			lines: [
				`$ adb -s ${serial} reboot`,
				`sent to ${serial}`,
				"[bench] Simulated. The handset was not rebooted."
			]
		};
	}
	if (action === "recovery") {
		device.stateLabel = "recovery";
		return {
			ok: true,
			station: next,
			kind: "activity",
			log: `${serial} marked recovery`,
			lines: [
				`$ adb -s ${serial} reboot recovery`,
				`sent to ${serial}`,
				"[bench] Simulated. State label set to recovery."
			]
		};
	}
	device.mode = "fastboot";
	device.pid = "4EE0";
	device.stateLabel = "fastboot";
	return {
		ok: true,
		station: next,
		kind: "activity",
		log: `${serial} moved to fastboot`,
		lines: [
			`$ adb -s ${serial} reboot bootloader`,
			`sent to ${serial}`,
			"[bench] Simulated. Mode is now fastboot."
		]
	};
}
var PRODUCTS = {
	"Pixel 8 Pro": "husky",
	"Pixel 7": "panther",
	"Galaxy S23": "dm1q",
	"Redmi Note 12": "topaz",
	"Nothing Phone (2)": "Pong"
};
function executeFastboot(station, action, args = {}) {
	const next = clone(station);
	if (!next.env.platformToolsInstalled || !next.env.platformToolsOnPath || !next.env.fastbootResponds) {
		const line = !next.env.platformToolsInstalled ? "'fastboot' is not recognized as an internal or external command." : "fastboot is not on PATH or did not respond.";
		return {
			ok: false,
			lines: ["$ fastboot", line],
			station: next,
			log: line,
			kind: "error"
		};
	}
	const device = fastbootDevice(next);
	if (!device) return {
		ok: false,
		station: next,
		kind: "error",
		log: "Fastboot found no device",
		lines: [
			"$ fastboot devices",
			"",
			"error: no devices in fastboot"
		]
	};
	const product = PRODUCTS[device.name] ?? device.model.toLowerCase();
	if (action === "info") return {
		ok: true,
		station: next,
		kind: "activity",
		log: `fastboot getvar ${device.serial}`,
		lines: [
			`$ fastboot -s ${device.serial} getvar all`,
			`(bootloader) product:${product}`,
			`(bootloader) serialno:${device.serial}`,
			`(bootloader) unlocked:${device.bootloader === "unlocked" ? "yes" : "no"}`,
			`(bootloader) secure:${device.bootloader === "unlocked" ? "no" : "yes"}`,
			`(bootloader) version-bootloader:${product}-16.2-13239512`,
			`(bootloader) version-os:${device.androidVersion}`,
			`(bootloader) current-slot:a`,
			"(bootloader) max-download-size:0x10000000",
			"Finished. Total time: 0.084s"
		]
	};
	if (action === "unlock") {
		if (!next.env.isAdmin) return {
			ok: false,
			station: next,
			kind: "error",
			log: "Unlock refused: not elevated",
			lines: [
				"$ fastboot flashing unlock",
				"FAILED (command write failed (No such device or address))",
				"Not running as administrator."
			]
		};
		device.bootloader = "unlocked";
		return {
			ok: true,
			station: next,
			kind: "activity",
			log: `Bootloader unlock flag set on ${device.serial}`,
			lines: [
				`$ fastboot -s ${device.serial} flashing unlock`,
				"(bootloader) WARNING: Unlocking the bootloader will erase user data.",
				"OKAY [ 12.441s]",
				"Finished. Total time: 12.448s",
				"[bench] Simulated lock flag only. No user data was erased."
			]
		};
	}
	if (action === "reboot") {
		device.mode = "adb";
		device.pid = device.manufacturer === "Samsung" ? "6860" : "4EE7";
		device.stateLabel = "device";
		return {
			ok: true,
			station: next,
			kind: "activity",
			log: `Fastboot reboot ${device.serial}`,
			lines: [
				`$ fastboot -s ${device.serial} reboot`,
				"Rebooting",
				"Finished. Total time: 0.021s",
				"[bench] Simulated. Mode is now ADB."
			]
		};
	}
	const partition = action === "recovery" ? "recovery" : args.partition || "boot";
	const image = args.image?.trim() || "";
	if (!image) return {
		ok: false,
		station: next,
		kind: "error",
		log: "Flash blocked: image path empty",
		lines: ["$ fastboot flash", "error: image path is required"]
	};
	if (device.bootloader === "locked" && partition !== "recovery") return {
		ok: false,
		station: next,
		kind: "error",
		log: `Flash blocked: ${device.serial} bootloader locked`,
		lines: [
			`$ fastboot -s ${device.serial} flash ${partition} ${image}`,
			"Sending",
			"FAILED (remote: 'not allowed in locked state')",
			"Finished. Total time: 0.011s"
		]
	};
	return {
		ok: true,
		station: next,
		kind: "activity",
		log: `Simulated flash ${partition} on ${device.serial}`,
		lines: [
			`$ fastboot -s ${device.serial} flash ${partition} ${image}`,
			`Sending '${partition}' (98304 KB)            OKAY [  2.104s]`,
			`Writing '${partition}'                       OKAY [  0.331s]`,
			"Finished. Total time: 2.448s",
			"[bench] Simulated write. The image file was not opened."
		]
	};
}
function executeMtk(station, action, backupDir) {
	const next = clone(station);
	if (!mtkReady(next)) {
		const line = "Blocked. MTKClient dependencies are not satisfied.";
		return {
			ok: false,
			lines: ["$ mtkclient", line],
			station: next,
			log: line,
			kind: "error"
		};
	}
	if (!next.env.isAdmin && (action === "unlock" || action === "dump" || action === "backup")) {
		const line = "This MTKClient action needs an elevated process.";
		return {
			ok: false,
			lines: ["$ mtkclient", line],
			station: next,
			log: line,
			kind: "error"
		};
	}
	const device = mtkDevice(next);
	if (!device) return {
		ok: false,
		station: next,
		kind: "error",
		log: "No preloader device",
		lines: [
			"$ python -m mtkclient",
			"[mtkclient] Waiting for preloader... timeout 15s",
			"[mtkclient] No MTK device. Power off, hold Volume Down, connect USB."
		]
	};
	const header = [
		"$ python -m mtkclient",
		"[mtkclient] Port - Device detected",
		"[mtkclient] Preloader - CPU: MT6769/MT6768",
		"[mtkclient] Preloader - HW code: 0x707",
		"[mtkclient] Preloader - Target config: 0xe5",
		"[mtkclient] Preloader - SBC enabled: True",
		"[mtkclient] DA - Upload acknowledged",
		`[mtkclient] Device: ${device.name} (${device.model})`,
		`[mtkclient] Port: ${device.comPort || "USB"}  VID ${device.vid} PID ${device.pid}`
	];
	if (action === "detect" || action === "info") return {
		ok: true,
		station: next,
		kind: "activity",
		log: `MTK info ${device.model}`,
		lines: [
			...header,
			`[mtkclient] Android: ${device.androidVersion}`,
			`[mtkclient] Bootloader: ${device.bootloader}`,
			`[mtkclient] Serial: ${device.serial}`
		]
	};
	if (action === "unlock") {
		device.bootloader = "unlocked";
		return {
			ok: true,
			station: next,
			kind: "activity",
			log: `MTK unlock flag set on ${device.model}`,
			lines: [
				...header,
				"[mtkclient] Sej - HACC init",
				"[mtkclient] Unlock: seccfg rewritten (simulated)",
				"[mtkclient] Bootloader status: unlocked",
				"[bench] Simulated. User data was not wiped and no partition was written."
			]
		};
	}
	const dest = backupDir.replace(/\\$/u, "");
	const parts = [
		"boot",
		"vbmeta",
		"dtbo",
		"vendor_boot",
		"super",
		"nvram",
		"nvcfg",
		"protect1",
		"protect2",
		"lk",
		"tee",
		"gz"
	];
	const verb = action === "dump" ? "Dumping" : "Backing up";
	return {
		ok: true,
		station: next,
		kind: "activity",
		log: `MTK ${action} listed for ${device.model}`,
		lines: [
			...header,
			...parts.map((part) => `[mtkclient] ${verb} ${part} -> ${dest}\\${device.model}\\${part}.img`),
			`[mtkclient] ${parts.length} partitions listed.`,
			"[bench] Simulated. No firmware bytes were written."
		]
	};
}
function MtkToolkit() {
	const station = useAuditor((state) => state.station);
	const backupDir = useAuditor((state) => state.settings.backupDir);
	const lines = useAuditor((state) => state.consoles.mtk);
	const ready = mtkReady(station);
	const checks = mtkReadiness(station);
	const device = station.devices.find((item) => item.mode === "mtk-preloader");
	const play = usePlayer("mtk");
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "flex flex-col gap-4",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
				title: "MTK toolkit",
				hint: "Detect, read, dump, unlock, and backup run only when Python, PATH, UsbDk, both MediaTek drivers, and libusb are clear."
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("h2", {
						className: "text-sm font-medium",
						children: "Readiness"
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("ul", {
						className: "mt-3 grid gap-2 sm:grid-cols-2",
						children: checks.map((check) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("li", {
							className: "flex items-start gap-2 text-sm",
							children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: check.ok ? "tone-ok check-dot mt-1.5" : "tone-bad check-dot mt-1.5",
								"aria-hidden": true
							}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("span", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: "block",
								children: check.label
							}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: "block text-xs text-muted",
								children: check.detail
							})] })]
						}, check.id))
					}),
					!ready ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
						className: "mt-3 text-sm text-muted",
						children: "Actions stay off until every indicator is clear. Install the MediaTek package. It repairs the preloader, UsbDk, and Python PATH together."
					}) : null
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ActionGrid, {
				disabled: !ready || play.busy,
				actions: [
					["Detect device", () => play.run(executeMtk(useAuditor.getState().station, "detect", backupDir))],
					["Read device info", () => play.run(executeMtk(useAuditor.getState().station, "info", backupDir))],
					["Dump partitions", () => play.ask({
						title: "Dump partitions?",
						body: `The bench lists the partition map for ${device?.name ?? "the device"} under ${backupDir}. No firmware is written.`,
						confirmLabel: "Dump",
						run: () => play.run(executeMtk(useAuditor.getState().station, "dump", backupDir))
					})],
					["Unlock bootloader", () => play.ask({
						title: "Unlock the MediaTek bootloader?",
						body: "On a real device this can wipe user data and blow a fuse policy. The bench only flips the simulated lock flag after you confirm.",
						confirmLabel: "Unlock",
						run: () => play.run(executeMtk(useAuditor.getState().station, "unlock", backupDir))
					})],
					["Backup firmware", () => play.ask({
						title: "Back up firmware?",
						body: `Partition names are listed under ${backupDir}. The bench does not copy images.`,
						confirmLabel: "Back up",
						run: () => play.run(executeMtk(useAuditor.getState().station, "backup", backupDir))
					})]
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConsolePane, {
				lines,
				onClear: play.clear
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConfirmDialog, {
				open: play.pending !== null,
				title: play.pending?.title ?? "",
				body: play.pending?.body ?? "",
				confirmLabel: play.pending?.confirmLabel ?? "Continue",
				onConfirm: () => play.confirm(),
				onOpenChange: (next) => {
					if (!next) play.setPending(null);
				}
			})
		]
	});
}
function AdbToolkit() {
	const lines = useAuditor((state) => state.consoles.adb);
	const play = usePlayer("adb");
	const device = useAuditor((state) => state.station.devices.find((item) => item.mode === "adb"));
	const run = (action) => play.run(executeAdb(useAuditor.getState().station, action));
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "flex flex-col gap-4",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
				title: "ADB",
				hint: device ? `${device.name} · ${device.serial} · ${device.stateLabel}` : "No device is in Android mode on this bench."
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ActionGrid, {
				disabled: play.busy,
				actions: [
					["Start ADB", () => run("start")],
					["Kill server", () => run("kill")],
					["Reconnect", () => run("reconnect")],
					["Reboot system", () => run("reboot")],
					["Reboot recovery", () => run("recovery")],
					["Reboot bootloader", () => run("bootloader")]
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConsolePane, {
				lines,
				onClear: play.clear
			})
		]
	});
}
function FastbootToolkit() {
	const lines = useAuditor((state) => state.consoles.fastboot);
	const device = useAuditor((state) => state.station.devices.find((item) => item.mode === "fastboot"));
	const play = usePlayer("fastboot");
	const [partition, setPartition] = (0, import_react.useState)("boot");
	const [image, setImage] = (0, import_react.useState)("D:\\ADHA\\images\\boot.img");
	const run = (action, args) => play.run(executeFastboot(useAuditor.getState().station, action, args));
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "flex flex-col gap-4",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(PageIntro, {
				title: "Fastboot",
				hint: device ? `${device.name} · ${device.serial} · bootloader ${device.bootloader}` : "No device is in the bootloader. Reboot one from ADB first."
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("section", {
				className: "panel grid gap-3 sm:grid-cols-2",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("label", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
					className: "lbl",
					children: "Partition"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("select", {
					className: "field",
					value: partition,
					onChange: (event) => setPartition(event.target.value),
					children: [
						"boot",
						"recovery",
						"vbmeta",
						"dtbo",
						"vendor_boot",
						"super"
					].map((name) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("option", {
						value: name,
						children: name
					}, name))
				})] }), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("label", { children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
					className: "lbl",
					children: "Image path"
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("input", {
					className: "field",
					value: image,
					onChange: (event) => setImage(event.target.value)
				})] })]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ActionGrid, {
				disabled: play.busy,
				actions: [
					["Get device info", () => run("info")],
					["Unlock bootloader", () => play.ask({
						title: "Unlock bootloader?",
						body: `On a real ${device?.name ?? "device"} this erases user data. The bench only changes the simulated lock flag for ${device?.serial ?? "the current device"}.`,
						confirmLabel: "Unlock",
						run: () => run("unlock")
					})],
					["Flash image", () => play.ask({
						title: `Flash ${partition}?`,
						body: `The command would write ${image || "(no path)"} to ${partition}. The bench records it and does not open the file. A locked bootloader is rejected.`,
						confirmLabel: "Flash",
						run: () => run("flash", {
							partition,
							image
						})
					})],
					["Flash recovery", () => play.ask({
						title: "Flash recovery?",
						body: `This targets the recovery partition with ${image || "(no path)"}. Simulated only.`,
						confirmLabel: "Flash recovery",
						run: () => run("recovery", { image })
					})],
					["Reboot device", () => run("reboot")]
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConsolePane, {
				lines,
				onClear: play.clear
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(ConfirmDialog, {
				open: play.pending !== null,
				title: play.pending?.title ?? "",
				body: play.pending?.body ?? "",
				confirmLabel: play.pending?.confirmLabel ?? "Continue",
				onConfirm: () => play.confirm(),
				onOpenChange: (next) => {
					if (!next) play.setPending(null);
				}
			})
		]
	});
}
function ActionGrid({ actions, disabled }) {
	return /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
		className: "flex flex-wrap gap-2",
		children: actions.map(([label, run]) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
			type: "button",
			className: "btn btn-secondary",
			disabled,
			onClick: run,
			children: label
		}, label))
	});
}
function usePlayer(channel) {
	const pushConsole = useAuditor((state) => state.pushConsole);
	const clearConsole = useAuditor((state) => state.clearConsole);
	const applyResult = useAuditor((state) => state.applyResult);
	const [busy, setBusy] = (0, import_react.useState)(false);
	const [pending, setPending] = (0, import_react.useState)(null);
	const jobRef = (0, import_react.useRef)(null);
	const alive = (0, import_react.useRef)(true);
	(0, import_react.useEffect)(() => {
		alive.current = true;
		return () => {
			alive.current = false;
		};
	}, []);
	async function run(result) {
		setBusy(true);
		for (const line of result.lines) {
			pushConsole(channel, line);
			await wait$1(70);
			if (!alive.current) break;
		}
		applyResult({
			station: result.station,
			log: result.log,
			kind: result.kind
		});
		if (alive.current) setBusy(false);
	}
	return {
		busy,
		pending,
		setPending,
		run,
		clear: () => clearConsole(channel),
		ask: (next) => {
			jobRef.current = next;
			setPending(next);
		},
		confirm: () => {
			const job = jobRef.current;
			jobRef.current = null;
			setPending(null);
			job?.run();
		}
	};
}
function wait$1(ms) {
	return new Promise((resolve) => setTimeout(resolve, ms));
}
var STAGES = [
	"Win32_PnPEntity",
	"pnputil /enum-drivers",
	"driverquery /v",
	"adb devices",
	"fastboot devices",
	"USB VID/PID",
	"PATH, services, elevation"
];
function AuditorApp() {
	const view = useAuditor((state) => state.view);
	const setView = useAuditor((state) => state.setView);
	const scenarioId = useAuditor((state) => state.scenarioId);
	const selectScenario = useAuditor((state) => state.selectScenario);
	const settings = useAuditor((state) => state.settings);
	const recordScan = useAuditor((state) => state.recordScan);
	const station = useAuditor((state) => state.station);
	const [navOpen, setNavOpen] = (0, import_react.useState)(false);
	const [stage, setStage] = (0, import_react.useState)(-1);
	const safeView = VIEWS.some((item) => item.id === view) ? view : "dashboard";
	(0, import_react.useEffect)(() => {
		document.documentElement.dataset.theme = settings.theme;
	}, [settings.theme]);
	async function scan() {
		if (stage >= 0) return;
		for (let index = 0; index < STAGES.length; index += 1) {
			setStage(index);
			await wait(200);
		}
		recordScan();
		setStage(-1);
		toast("Scan finished");
	}
	function open(next) {
		setView(next);
		setNavOpen(false);
	}
	return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "app-shell flex h-dvh overflow-hidden bg-bg text-fg",
		children: [
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("aside", {
				className: "no-print hidden w-60 shrink-0 flex-col border-r border-border bg-surface p-3 md:flex",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)(BrandMark, {}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)(NavList, {
						view: safeView,
						onSelect: open
					}),
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
						className: "mt-auto px-3 pt-4 text-xs text-subtle",
						children: "Simulated station. Not your PC."
					})
				]
			}),
			/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
				className: "flex min-w-0 flex-1 flex-col",
				children: [
					/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("header", {
						className: "no-print flex flex-wrap items-center gap-2 border-b border-border px-4 py-3 md:px-6",
						children: [
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
								type: "button",
								className: "btn btn-ghost md:hidden",
								"aria-label": "Open menu",
								onClick: () => setNavOpen(true),
								children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Menu, {
									className: "size-4",
									"aria-hidden": true
								})
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", {
								className: "min-w-0 md:hidden",
								children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
									className: "text-sm font-medium",
									children: "ADHA Pro"
								})
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsxs)("label", {
								className: "min-w-0 flex-1 md:max-w-xs",
								children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
									className: "sr-only",
									children: "Bench"
								}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("select", {
									className: "field",
									value: scenarioId,
									onChange: (event) => selectScenario(event.target.value),
									children: SCENARIO_LIST.map((item) => /* @__PURE__ */ (0, import_jsx_runtime.jsx)("option", {
										value: item.id,
										children: item.label
									}, item.id))
								})]
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", {
								className: "pill",
								children: station.env.isAdmin ? "Administrator" : "Standard user"
							}),
							/* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
								type: "button",
								className: "btn btn-primary",
								onClick: () => void scan(),
								disabled: stage >= 0,
								children: stage >= 0 ? "Scanning" : "Scan"
							})
						]
					}),
					stage >= 0 ? /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
						className: "no-print border-b border-border px-4 py-2 text-xs text-muted md:px-6",
						children: [
							"Scanning ",
							STAGES[stage],
							" · ",
							stage + 1,
							"/",
							STAGES.length
						]
					}) : null,
					/* @__PURE__ */ (0, import_jsx_runtime.jsx)("main", {
						className: "app-main min-h-0 flex-1 overflow-y-auto px-4 py-5 md:px-6",
						children: /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
							className: "mx-auto flex w-full max-w-6xl flex-col gap-4",
							children: [
								safeView === "dashboard" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Dashboard, {}) : null,
								safeView === "devices" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Devices, { onScan: () => void scan() }) : null,
								safeView === "audit" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Audit, { onScan: () => void scan() }) : null,
								safeView === "installer" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Installer, {}) : null,
								safeView === "repair" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Repair, {}) : null,
								safeView === "mtk" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(MtkToolkit, {}) : null,
								safeView === "adb" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(AdbToolkit, {}) : null,
								safeView === "fastboot" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(FastbootToolkit, {}) : null,
								safeView === "reports" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Reports, {}) : null,
								safeView === "activity" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(Activity, {}) : null,
								safeView === "settings" ? /* @__PURE__ */ (0, import_jsx_runtime.jsx)(SettingsView, {}) : null
							]
						})
					})
				]
			}),
			navOpen ? /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
				className: "no-print fixed inset-0 z-40 md:hidden",
				children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", {
					type: "button",
					className: "absolute inset-0 bg-scrim",
					"aria-label": "Close menu",
					onClick: () => setNavOpen(false)
				}), /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
					className: "absolute inset-y-0 left-0 flex w-72 flex-col bg-surface p-3",
					children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)(BrandMark, {}), /* @__PURE__ */ (0, import_jsx_runtime.jsx)(NavList, {
						view: safeView,
						onSelect: open
					})]
				})]
			}) : null,
			/* @__PURE__ */ (0, import_jsx_runtime.jsx)(Toaster, { theme: settings.theme === "paper" ? "light" : "dark" })
		]
	});
}
function wait(ms) {
	return new Promise((resolve) => setTimeout(resolve, ms));
}
function Home() {
	const [ready, setReady] = (0, import_react.useState)(false);
	(0, import_react.useEffect)(() => setReady(true), []);
	if (!ready) return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", {
		className: "flex h-dvh bg-bg text-fg",
		children: [/* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { className: "hidden w-60 border-r border-border md:block" }), /* @__PURE__ */ (0, import_jsx_runtime.jsx)("main", {
			className: "flex flex-1 items-center px-6",
			children: /* @__PURE__ */ (0, import_jsx_runtime.jsx)("p", {
				className: "text-sm text-muted",
				children: "Loading station…"
			})
		})]
	});
	return /* @__PURE__ */ (0, import_jsx_runtime.jsx)(AuditorApp, {});
}
//#endregion
export { Home as component };
