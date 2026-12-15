# API reference — `vescentcomb`

Generated from the source by `tools/gen_api_reference.py`: each public class, function and method with its signature and the first paragraph of its docstring. Built-in add-ons are listed under `vescentcomb_addons.<id>`, the name scripts import them by (after the add-on loader has run, e.g. via `vescentcomb.discovery.connect_all()` or `vescentcomb.addonkit.load_enabled()`). The SLICE-FPGA-II vendor code (`comb_lock/fpga/`) is not listed.

## Modules

- [`vescentcomb._build`](#vescentcomb_build)
- [`vescentcomb.addonkit`](#vescentcombaddonkit)
- [`vescentcomb.addonkit.api`](#vescentcombaddonkitapi)
- [`vescentcomb.addonkit.installer`](#vescentcombaddonkitinstaller)
- [`vescentcomb.addonkit.loader`](#vescentcombaddonkitloader)
- [`vescentcomb.addonkit.manifest`](#vescentcombaddonkitmanifest)
- [`vescentcomb.addonkit.registry`](#vescentcombaddonkitregistry)
- [`vescentcomb.cli`](#vescentcombcli)
- [`vescentcomb.comb_status`](#vescentcombcomb_status)
- [`vescentcomb.core`](#vescentcombcore)
- [`vescentcomb.core.base`](#vescentcombcorebase)
- [`vescentcomb.core.claims`](#vescentcombcoreclaims)
- [`vescentcomb.core.options`](#vescentcombcoreoptions)
- [`vescentcomb.core.serialio`](#vescentcombcoreserialio)
- [`vescentcomb.core.units`](#vescentcombcoreunits)
- [`vescentcomb.core.visaio`](#vescentcombcorevisaio)
- [`vescentcomb.datafile`](#vescentcombdatafile)
- [`vescentcomb.discovery`](#vescentcombdiscovery)
- [`vescentcomb.dsp`](#vescentcombdsp)
- [`vescentcomb.gui`](#vescentcombgui)
- [`vescentcomb.gui.app`](#vescentcombguiapp)
- [`vescentcomb.gui.cards`](#vescentcombguicards)
- [`vescentcomb.gui.connections`](#vescentcombguiconnections)
- [`vescentcomb.gui.help`](#vescentcombguihelp)
- [`vescentcomb.gui.log_window`](#vescentcombguilog_window)
- [`vescentcomb.gui.main_window`](#vescentcombguimain_window)
- [`vescentcomb.gui.options_panel`](#vescentcombguioptions_panel)
- [`vescentcomb.gui.page_base`](#vescentcombguipage_base)
- [`vescentcomb.gui.pages`](#vescentcombguipages)
- [`vescentcomb.gui.pages.overview`](#vescentcombguipagesoverview)
- [`vescentcomb.gui.plots`](#vescentcombguiplots)
- [`vescentcomb.gui.reference_panel`](#vescentcombguireference_panel)
- [`vescentcomb.gui.stall_monitor`](#vescentcombguistall_monitor)
- [`vescentcomb.gui.theme`](#vescentcombguitheme)
- [`vescentcomb.gui.widgets`](#vescentcombguiwidgets)
- [`vescentcomb.gui.windows`](#vescentcombguiwindows)
- [`vescentcomb.gui.windows.base`](#vescentcombguiwindowsbase)
- [`vescentcomb.gui.worker`](#vescentcombguiworker)
- [`vescentcomb.settings`](#vescentcombsettings)
- [`vescentcomb.sigproc`](#vescentcombsigproc)
- [`vescentcomb_addons.comb_lock`](#vescentcomb_addonscomb_lock)
- [`vescentcomb_addons.comb_lock.autotune`](#vescentcomb_addonscomb_lockautotune)
- [`vescentcomb_addons.comb_lock.collect`](#vescentcomb_addonscomb_lockcollect)
- [`vescentcomb_addons.comb_lock.comb_link`](#vescentcomb_addonscomb_lockcomb_link)
- [`vescentcomb_addons.comb_lock.comb_tooth`](#vescentcomb_addonscomb_lockcomb_tooth)
- [`vescentcomb_addons.comb_lock.counter_offset`](#vescentcomb_addonscomb_lockcounter_offset)
- [`vescentcomb_addons.comb_lock.drift_recal`](#vescentcomb_addonscomb_lockdrift_recal)
- [`vescentcomb_addons.comb_lock.features`](#vescentcomb_addonscomb_lockfeatures)
- [`vescentcomb_addons.comb_lock.ffc100`](#vescentcomb_addonscomb_lockffc100)
- [`vescentcomb_addons.comb_lock.gps_lock`](#vescentcomb_addonscomb_lockgps_lock)
- [`vescentcomb_addons.comb_lock.hp8168`](#vescentcomb_addonscomb_lockhp8168)
- [`vescentcomb_addons.comb_lock.hp8563e`](#vescentcomb_addonscomb_lockhp8563e)
- [`vescentcomb_addons.comb_lock.hp8563e_sim`](#vescentcomb_addonscomb_lockhp8563e_sim)
- [`vescentcomb_addons.comb_lock.laser_setpoints`](#vescentcomb_addonscomb_locklaser_setpoints)
- [`vescentcomb_addons.comb_lock.laser_sim`](#vescentcomb_addonscomb_locklaser_sim)
- [`vescentcomb_addons.comb_lock.laser_stability`](#vescentcomb_addonscomb_locklaser_stability)
- [`vescentcomb_addons.comb_lock.opl2_drift`](#vescentcomb_addonscomb_lockopl2_drift)
- [`vescentcomb_addons.comb_lock.opl_hop`](#vescentcomb_addonscomb_lockopl_hop)
- [`vescentcomb_addons.comb_lock.overview`](#vescentcomb_addonscomb_lockoverview)
- [`vescentcomb_addons.comb_lock.rail_relock`](#vescentcomb_addonscomb_lockrail_relock)
- [`vescentcomb_addons.comb_lock.rigol_mho5104`](#vescentcomb_addonscomb_lockrigol_mho5104)
- [`vescentcomb_addons.comb_lock.scope_owner`](#vescentcomb_addonscomb_lockscope_owner)
- [`vescentcomb_addons.comb_lock.scope_sim`](#vescentcomb_addonscomb_lockscope_sim)
- [`vescentcomb_addons.comb_lock.sim`](#vescentcomb_addonscomb_locksim)
- [`vescentcomb_addons.comb_lock.slicefpga`](#vescentcomb_addonscomb_lockslicefpga)
- [`vescentcomb_addons.comb_lock.sliceopl`](#vescentcomb_addonscomb_locksliceopl)

## `vescentcomb._build`

Which patch this code is at — and, inside a built exe, when and from what it was built.

### `info()`

version / patch; in a built exe also the build date and git commit (build.json, written by the build).

### `summary()`


## `vescentcomb.addonkit`

vescentcomb add-on system.


## `vescentcomb.addonkit.api`

The object every add-on's ``register(api)`` receives.

### class `AddonAPI(info, registry=…)`

- `add_chain_pill(self, key, caption, role, update, order=100)` — A status pill in the top lock-chain bar, updated from ``role``'s polls.
- `add_device(self, kind, cls, label='')` — An instrument driver class (subclass of vescentcomb.Device).
- `add_menu_action(self, menu, label, fn)` — An entry in the main menu bar; ``fn(main_window)``.
- `add_opener(self, kind, fn)` — How to open a found instrument. Serial instruments use ``serial_opener``; VISA ones need none.
- `add_overview_panel(self, key, cls, span='card', order=100)` — A panel on the Overview page. ``span`` is "card" (one grid cell) or "wide" (full row).
- `add_page(self, key, label, cls, role=None, section='', order=100)` — A page in the main window's navigation (``cls`` subclasses vescentcomb.gui.page_base.Page).
- `add_reference(self, role, input, mode='switch', status=None, option=None, detail=None, note='')` — Declare how ``role`` uses the 10 MHz (GPS) reference, for the Overview reference list.
- `add_role(self, role, label, kinds, capabilities=(), poll_s=1.0, bench_row=False, order=100)` — A job on the bench ("opl2", "scope", "sa"…). Calling it again for an existing role adds kinds, so a second add-on can plug a new instrument model into a role another add-on owns.
- `add_safe_standby(self, role, description)` — Safe standby / quit call ``safe_state()`` on this role (laser output off, emission off …).
- `add_scanner(self, name, label, scan)` — Anything that isn't serial or VISA (Ethernet discovery, a drive, …).
- `add_serial_probe(self, name, match, probe, exclusive=False, priority=50)` — Identify a USB-serial port. ``match(PortInfo)`` decides from VID/PID only (no bytes sent).
- `add_sim(self, fn)` — ``fn(world)`` adds this add-on's simulated instruments (``"sim:install"`` string is fine).
- `add_summary(self, role, fn)` — One-line live summary for the Overview "Bench instruments" table.
- `add_visa_classifier(self, fn)` — ``fn(idn_string) -> kind | None`` for instruments that answer *IDN?.
- `add_visa_probe(self, name, probe, priority=50)` — For GPIB instruments that do NOT answer *IDN? (``probe(inst, resource, bus, opts)``).
- `add_window(self, key, label, cls, role=None, order=100)` — A separate instrument window (``cls`` subclasses vescentcomb.gui.windows.base.InstrumentWindow).
- `on_connect(self, kind, fn)` — Called with (device, settings) right after the GUI opens an instrument of this kind.
- `resolve(self, spec)`
- `serial_opener(cls, baudrate=115200, timeout=1.0, **kw)` — Opener for drivers whose constructor takes ``(port, ser=...)``.


## `vescentcomb.addonkit.installer`

Requirement checks and pip installs for add-ons.

### `is_satisfied(req)`

True when the distribution is installed (and the version matches, when packaging is available).

### `missing(reqs)`

### `pip_command(reqs)`

### `pip_install(reqs, log=None, timeout=900)`

Install with the same Python that runs vescentcomb. Returns (ok, combined output).


## `vescentcomb.addonkit.loader`

Find add-on folders, check/install their requirements, import them and call ``register(api)``.

### `addon_dirs(settings=None)`

### `create_from_template(dest_dir, addon_id, name, cls_name='', role='', kind='')`

Copy the template add-on to ``dest_dir/addon_id`` with names filled in.

### `default_user_dir()`

### `ensure_loaded(settings=None, **kw)`

Load the enabled add-ons once per process (scripts get this through discovery). Without ``settings`` the user's settings file decides which add-ons are on, as in the GUI.

### `last_scan()`

### `load(addon_id, settings=None, auto_install=True, log=…)`

Load one add-on (and what it depends on) even if it is unchecked; return its package.

### `load_enabled(settings=None, auto_install=None, installer=None, log=None, include_all=False, only=None)`

Load every enabled add-on (dependencies first). ``include_all`` ignores the checkboxes.

### `load_one(info, settings=None, auto_install=True, installer=None, log=None)`

### `reset()`

Forget every loaded add-on (tests, or before a reload).

### `scan(settings=None)`

Read every manifest (no add-on code is imported). Returns {id: AddonInfo} in display order.

### `user_dirs(settings=None)`


## `vescentcomb.addonkit.manifest`

Add-on manifests (``addon.toml``) — read without importing any add-on code.

### class `AddonInfo(id, name, path, version='0.0.0', type='tool', category='Instruments', description='', author='', requires=…, depends=…, optional=…, vescentcomb='', entry='register', default_enabled=True, builtin=False, enabled=False, state='not loaded', error='', missing=…, overrides_builtin=False)`

Everything the manager shows about one add-on folder.

- `label`
- `module_name`

### `load_toml(path)`

### `read_manifest(folder, builtin=False)`


## `vescentcomb.addonkit.registry`

What the loaded add-ons contribute. The shell (discovery, GUI, simulator) reads only this.

### class `ChainSpec(key, caption, role, update, order=100, addon='')`


### class `DriverSpec(kind, cls, label, addon='', package='')`

- `get(self)`

### class `RefSpec(role, input, mode='switch', status=None, option=None, detail=None, note='', addon='')`

How one instrument uses the shared 10 MHz (GPS) reference — shown in the Overview list.


### class `Registry(addons=…, roles=…, drivers=…, serial_probes=…, visa_classifiers=…, visa_probes=…, scanners=…, openers=…, on_connect=…, pages=…, windows=…, overview=…, chain=…, safe_standby=…, summaries=…, sim_hooks=…, menu_actions=…, references=…)`

- `clear(self)`
- `driver(self, kind)`
- `role_label(self, role)`
- `roles_for_kind(self, kind)`
- `roles_with(self, capability)`

### class `RoleSpec(role, label, kinds, addon='', capabilities=(), poll_s=1.0, bench_row=False, order=100)`

- `poll_interval(self, settings)`

### class `Scanner(name, label, scan, addon='')`


### class `SerialProbe(name, match, probe, exclusive=False, priority=50, addon='')`


### class `UISpec(key, label, cls, role=None, section='', order=100, addon='', package='')`

- `get(self)`

### class `VisaSilentProbe(name, probe, priority=50, addon='')`


### `resolve(spec, package)`

'module:Name' relative to an add-on package -> object (or pass objects through).


## `vescentcomb.cli`

Vescent Lock Management (FFC-100 comb → GPS, laser → comb) — command-line tool.

### class `Ctx(args)`

- `close(self)`
- `found_for(self, role)` — The saved instrument for ``role`` (no scan); in --sim mode, or if nothing is saved, a scan.
- `open(self, role)`
- `out(self, obj, text=None)`

### `build_parser(extra=None)`

### `cmd_do(ctx, a)`

### `cmd_get(ctx, a)`

### `cmd_info(ctx, a)`

### `cmd_lock(ctx, a)`

### `cmd_options(ctx, a)`

### `cmd_params(ctx, a)`

### `cmd_poll(ctx, a)`

### `cmd_roles(ctx, a)`

### `cmd_scan(ctx, a)`

### `cmd_set(ctx, a)`

### `cmd_status(ctx, a)`

### `main(argv=None)`

### `run(argv=None, extra_parsers=None, extra_commands=None)`


## `vescentcomb.comb_status`

Comb status file: what the Laser Lock application reads to know the comb is locked.

### class `StatusWriter(hub, settings, period_s=1.0)`

- `snapshot(self)`
- `write(self)`


## `vescentcomb.core`


## `vescentcomb.core.base`

Common base for every instrument driver.

### class `Device()`

Base class. Subclasses set ``KIND`` and implement the hooks below.

- `close(self)`
- `diff(self, saved, keys=None, rel_tol=1e-09)` — Compare live settings against a saved snapshot -> {key: (live, saved)}.
- `find(cls, serial=None, **kw)` — Locate this instrument (by USB ID / *IDN? / serial) and open it.
- `identify(self)`
- `poll(self)` — Fast status read used by the GUI at ~1 Hz. Defaults to snapshot().
- `restore(self, snap, keys=None)` — Write back restorable settings from a snapshot.
- `safe_state(self)` — Put the instrument in a state that is safe to walk away from.
- `snapshot(self)`

### class `DeviceError(…)`

Instrument did not respond, rejected a command, or returned garbage.


### class `Identity(kind, model='', serial='', firmware='', raw='', extra=…)`

- `as_dict(self)`
- `key` — Stable key used to match a physical unit to a role.

### class `SafetyError(…)`

A request was refused because it would violate a hard safety rule.



## `vescentcomb.core.claims`

Cross-app instrument claims: an instrument connected in one app can't be connected in another.

### class `InUse(address, app)`


### `claim(address)`

Claim the instrument for this app. Returns None on success, or the name of the app holding it.

### `folder()`

### `holder(address)`

Name of another running app that holds this instrument, else None.

### `key(address)`

One key per physical instrument: USB VISA resources by vendor/product/serial (the '::0::' interface number and suffix are dropped), everything else by its normalised address.

### `release(address)`

### `release_all()`


## `vescentcomb.core.options`

Declarative instrument options.

### class `Opt(key, label, group='General', kind='number', get=None, set=None, choices=(), unit='', lo=None, hi=None, tip='', bools=('ON', 'OFF'), parse=None, scale=1.0, indexed=False)`

- `convert(self, raw)` — Instrument reply → Python value of this option's kind.
- `encode(self, value)` — Python value → text substituted for ``{v}`` in a SCPI ``set`` string.
- `pairs(self)`
- `readonly`

### class `OptionsMixin()`

Mixed into :class:`vescentcomb.core.base.Device`. Override ``options()`` for dynamic tables.

- `option(self, key)`
- `option_query(self, cmd)`
- `option_write(self, cmd)`
- `options(self)`
- `read_option(self, key)`
- `read_options(self, keys=None, group=None)`
- `write_option(self, key, value=None, readback=True)`

### `match_choice(raw, values)`

Map an instrument reply onto one of ``values`` (exact, numeric, or SCPI short/long form).


## `vescentcomb.core.serialio`

Serial helpers: an ASCII line transport and a port lister.

### class `PortInfo(device, description='', hwid='', vid=None, pid=None, serial_number='', manufacturer='')`

- `is_bluetooth`
- `usb_family` — Rough chip family from the USB vendor ID.

### class `SerialLine(port=None, baudrate=115200, timeout=1.0, eol='\r', quiet=0.05, ser=None)`

Thread-safe ASCII command/response transport.

- `close(self)`
- `is_open`
- `query(self, cmd, timeout=None)`
- `query_line(self, cmd, timeout=None, settle=0.002)` — Like ``query`` but returns as soon as a reply line has arrived — a line ending in CR or LF that is not just the echo of ``cmd`` — instead of waiting for the line to stay quiet for ``quiet`` seconds after every piece. For one-value replies (``READVOLT 1`` → ``0.0123``) this saves the 50 ms quiet wait per query. A reply that doesn't look like that (no line end, only the echo, a prompt) falls back to the quiet rule.
- `read(self, timeout=None)` — Wait for the reply to begin, then drain until the line goes quiet.
- `timeout`
- `write(self, cmd)`

### `list_serial_ports()`


## `vescentcomb.core.units`

Small unit helpers shared by drivers and the GUI.

### `ceil_125(val)`

Smallest 1-2-5 value ≥ val.

### `dbm_to_w(dbm)`

### `eng(value, unit='', digits=4)`

Engineering notation in powers of three: eng(2.5e7,'Hz') -> '25 MHz'.

### `first_125_below(val)`

Largest 1-2-5 step strictly below val.

### `nm_to_thz(nm)`

### `seq_125(lo, hi)`

Every 1-2-5 value from lo to hi inclusive (scope V/div and s/div steps).

### `snap_125(val)`

Nearest value on the 1-2-5 sequence.

### `snap_to_grid(value, step, origin=0.0)`

Nearest multiple of ``step`` (rounding up or down, whichever is closer).

### `thz_to_nm(thz)`

### `w_to_dbm(w)`


## `vescentcomb.core.visaio`

VISA helpers: a shared resource manager and a thread-safe instrument wrapper.

### class `VisaInstrument(resource=None, inst=None, timeout_ms=5000, read_termination='\n', write_termination='\n')`

Thin wrapper adding a lock, safe queries and timeout scoping.

- `clear(self)`
- `close(self)`
- `query(self, cmd, timeout_ms=None)`
- `query_binary_values(self, cmd, **kw)`
- `query_float(self, cmd, timeout_ms=None)`
- `read(self)`
- `read_raw(self)`
- `read_stb(self)`
- `set_timeout(self, ms)`
- `sleep(self, s)`
- `try_query(self, cmd, timeout_ms=None)` — Query that returns None on timeout instead of raising.
- `write(self, cmd)`

### `resource_manager(backend=None)`

One ResourceManager per process (opening several confuses NI-VISA).

### `set_resource_manager(rm)`

Inject a resource manager (used by the simulator).


## `vescentcomb.datafile`

Data files with the bench state in a header.

### class `CSVLog(path, kind='log', meta=None)`

Append-mode CSV (REC logs, scans): header written once when the file is created.

- `close(self)`
- `write(self, row)`

### `base_metadata(kind='')`

### `bench_metadata(bench)`

Metadata for scripts: every open device's snapshot (read-only) under ``instruments``.

### `current_metadata(kind='', extra=None)`

### `header_lines(meta)`

``# key: value`` lines; nested values are JSON on one line.

### `read_header(path)`

The ``# key: value`` header of a vescentcomb CSV back as a dict.

### `set_provider(fn)`

Register a function returning the current bench state (the GUI does this).

### `write_csv(path, header, columns=None, rows=None, kind='', meta=None, fmt='{:.10g}')`

Write a CSV with the metadata header. Give ``columns`` (one iterable per column) or ``rows``.


## `vescentcomb.discovery`

Find every instrument, identify it, and match it to its role by serial number.

### class `Bench(devices, scan, errors)`

Connected devices by role. ``bench.opl1``, ``bench.laser`` …

- `close(self)` — Safe state + close for every device.

### class `Found(kind, address, bus, model='', serial='', firmware='', how='', raw='', extra=…, role='', status='new', previous_address='')`

- `as_dict(self)`
- `label`

### class `Hooks()`

Indirection points so the simulator (or tests) can stand in for hardware.

- `get(self, name, default=None)`
- `reset(self)`
- `set(self, name, value)`

### class `ScanOptions(skip_bluetooth=True, serial=True, visa=True, serial_timeout=0.5, visa_timeout_ms=300, probe_exclusive_ports=False, exclude=(), scanners=…, extra_visa=())`


### class `ScanResult(found=…, skipped=…, unknown=…, duration_s=0.0, assignments=…, missing=…)`

- `by_kind(self, kind)`

### `assign_roles(result, saved_roles=None)`

Match found devices to roles: by (kind, serial) first, then by kind.

### `classify_idn(idn)`

### `connect_all(settings=None, opts=None, roles=None, remember=True, progress=None)`

Scan, match roles (by serial, from the settings file), open everything.

### `idn_query(port, eol, timeout, baudrate=115200, quiet=0.05)`

``*IDN?`` on a serial port with the given line ending ('' on no reply).

### `lan_addresses(settings)`

### `lan_resource(text)`

What you type → a VISA resource: "192.168.1.10" → TCPIP::192.168.1.10::INSTR; "192.168.1.20,gpib0,5" (LAN–GPIB gateway) → TCPIP::192.168.1.20::gpib0,5::INSTR; full resources as given.

### `open_found(f)`

Open a found instrument with its add-on's opener (VISA instruments need none). Claims it first: if another app has it connected, raises ``claims.InUse`` without touching it.

### `open_one(kind, serial=None, opts=None)`

Scan and open the first instrument of ``kind`` (optionally with ``serial``).

### `probe_visa_resource(rm, res, opts)`

### `remember_roles(result, settings)`

### `reopen(f)`

Open ``f`` again after it dropped off the bus (auto-reconnect).

### `scan_all(opts=None, progress=None, already_open=None)`

``already_open``: Found records of devices this session has open; they are listed without being probed again (an open COM port cannot be re-opened).

### `scan_serial(opts)`

### `scan_visa(opts)`

### `split_idn(idn)`

### `with_serial(port, baudrate, timeout, fn)`

Open ``port`` through the hook, run ``fn(ser)``, always close. Exceptions -> None.


## `vescentcomb.dsp`

Signal metrics shared by the beat check, auto-tune and frequency monitor.

### `amplitude_spectrum(v, dt, window='hann', unit='dBV', impedance=50.0)`

Single-sided amplitude spectrum of a real record.

### `carrier_to_pedestal_db(f, p_dbm, f0, exclude_hz, pedestal_hz)`

Carrier minus median pedestal level within ±pedestal_hz (higher is better).

### `integrated_phase_rms(v, dt, f0=None, band=(10.0, 1000000.0))`

RMS residual phase (rad) integrated over ``band`` (lower is better).

### `overlapping_adev(y_frac, tau0, ms=(1, 2, 4, 8, 16))`

Overlapping Allan deviation of fractional-frequency samples.

### `peak_frequency_fft(v, dt, fmin=0.0, fmax=None)`

Dominant frequency: Hann window + parabolic interpolation (from the notebook).

### `quicklook(v, dt, expected_hz, search_hz=1000000.0)`

Sub-bin frequency estimate. Returns (f_hz, sigma_f_hz, snr_db).

### `residual_phase(v, dt, f0=None, lp_hz=None)`

Demodulate at f0 and return the detrended, unwrapped phase (rad).

### `servo_bump_db(f, p_dbm, f0, inner_hz=10000.0, outer_hz=1000000.0)`

Highest point in the servo-bump annulus relative to the carrier (lower is better).


## `vescentcomb.gui`

PySide6 GUI. Launch with ``python -m vescentcomb.gui`` (add ``--sim`` for no hardware).


## `vescentcomb.gui.app`

Entry point: ``python -m vescentcomb.gui [--sim] [--settings PATH] [--no-scan]``.

### `install_wheel_guard(app)`

Number fields and dropdowns never change with the mouse wheel; the wheel scrolls the page instead.

### `main(argv=None)`


## `vescentcomb.gui.cards`

Reusable Overview building blocks for add-ons.

### class `OverviewPanel(hub, settings, main=None, title='', right=None)`

Base for anything placed on the Overview page by an add-on.

- `on_devices_changed(self)`
- `on_lost(self, role, why)` — ``role`` dropped out (not connected / reconnecting / no reply): stop showing its values as current.
- `on_poll(self, role, d)`

### class `RoleCard(hub, settings, main=None)`

- `on_devices_changed(self)`
- `on_lost(self, role, why)` — ``role`` dropped out (not connected / reconnecting / no reply): stop showing its values as current.
- `on_poll(self, role, d)`
- `transform(self, d)`


## `vescentcomb.gui.connections`

Startup dialog: scan, show what was found, assign roles (by serial), connect.

### class `ConnectionsDialog(parent, settings, simulated=False, already_open=None, identify_hook=None, failed=None, connected=None)`

- `chosen(self)` — role -> Found from the combo boxes (scanned, saved, already connected, or a port picked by hand).
- `connect_one(self, role)`
- `disconnect_one(self, role)`
- `identify(self, role)`
- `offline(self)`
- `options(self)`
- `reconnect_one(self, role)`
- `rescan(self, only=None)` — only = "serial" / "visa": scan that bus alone and keep the other section's results.
- `swap_opls(self)`


## `vescentcomb.gui.help`

Help → Manual (the docs, rendered) and Help → About (version, patch, build).

### class `AboutDialog(parent=None)`


### class `DiagnosticsDialog(hub, parent=None)`

- `refresh(self)`
- `text(self)`

### class `ManualDialog(parent=None)`


### `about_text()`

### `diagnostics(hub)`

[(label, value)] — the app as a whole, then one row per instrument.

### `docs_dir()`

docs/ beside the source (installed app) or inside the exe.


## `vescentcomb.gui.log_window`

Logs window: everything the app logs, for troubleshooting.

### class `LogBuffer(maxlen=20000)`

Process-wide log store (thread-safe enough: deque appends are atomic; Qt signal is queued).

- `add(self, level, source, text)`
- `open_file(self, folder)`

### class `LogWindow(settings=None)`

- `copy(self)`
- `refill(self)`
- `save(self)`

### `attach_hub(hub)`

Event log and device states from the GUI hub.

### `install(log_folder='')`

Start capturing (call once, early).


## `vescentcomb.gui.main_window`

Main window shell: lock-chain bar, navigation, pages, status bar, instrument windows.

### class `ChainPill(caption)`

- `set(self, text, state)`

### class `MainWindow(settings, simulated=False)`

- `after_lock_sequence(self)` — Pages re-read their instruments after a sequence changed them.
- `assign_unit(self, role, kind, serial)` — Point ``role`` at the unit with ``serial`` (OPL / laser dropdowns).
- `change_data_folder(self)`
- `closeEvent(self, e)` — Close and leave every instrument exactly as it is (outputs, locks, servos). The next start reconnects to the saved devices without changing them.
- `connect_found(self, chosen, scan, remember=True, opened=None, only=False, on_done=None, after=None)` — Connect ``chosen`` roles. Opening instruments (and their on-connect hooks) runs in a background thread, so a slow or hung port never freezes the window. ``only=True`` leaves other roles alone.
- `connect_role(self, role, f, on_done=None, after=None)` — Connect one role now (the device finder's per-device Connect button). ``after``: an Event to wait for first (the previous connection closing), waited for in the background.
- `disconnect_role(self, role)` — Close one role without touching the instrument; returns an Event set when it's closed.
- `metadata(self)` — Bench state written into the header of every data file (vescentcomb.datafile).
- `open_data_folder(self)`
- `open_finder(self, failed=None)` — Device finder. It does not scan by itself: it shows the saved assignments and the free ports for each role; press Rescan to probe.
- `open_logs(self)`
- `open_window(self, key)`
- `page_specs`
- `reconnect_role(self, role)` — The Reconnect button on a device's page: close the connection and open it again at the same address (the one in use, else the saved one). The instrument itself is not changed. Nothing known → the device finder opens. Returns False if there was nothing to reconnect to.
- `restart(self)` — Close (instruments left exactly as they are) and start again.
- `safe_standby(self)`
- `set_watchdog_box(self, state, msg='')` — Watchdog box in the top bar: OFF / waiting / ON (watching, ok) / relocking / problem.
- `show_about(self)`
- `show_diagnostics(self)`
- `show_manual(self)`
- `show_page(self, key)`
- `startup(self)` — Connect the devices saved last time, at their saved addresses — no scan. Anything that does not answer is listed in the device finder with the free ports it could be on.
- `switch_to_sim(self)`
- `toggle_rec(self, on)`
- `window_specs`

### `saved_found(role, s)`

A discovery.Found rebuilt from a saved role entry (no scan).


## `vescentcomb.gui.options_panel`

Setup tab built from a driver's ``OPTIONS`` table (see vescentcomb.core.options).

### class `OptionsPanel(hub, role, columns=2, intro='', groups=None, exclude_groups=None)`

- `read_all(self)`
- `read_one(self, key)`
- `refresh(self)`
- `showEvent(self, e)` — Options are read the first time the tab is actually shown, not when the window opens (some instruments flag an error for every setting they don't support).
- `write(self, key, value)`


## `vescentcomb.gui.page_base`

Base class for main-window pages.

### class `Page(hub, settings, main=None)`

A scrollable page bound to one or more roles. Subclasses build ``self.content``.

- `call(self, fn, on_done=None, log=None, role=None)`
- `connected`
- `header(self, title, sub='', pills=(), buttons=())`
- `on_devices_changed(self)`
- `on_poll(self, role, data)`
- `on_role_lost(self, role, why)` — ``role`` dropped out (not connected / reconnecting / no reply). On its own page every readout shows — and every status pill says unknown until the next good poll — never the last good value.
- `reconnect_button(self, role)` — Close this device's connection and open it again (the instrument's settings aren't changed).
- `remember_state(self, role=None)` — Read the device snapshot and store it as 'last session' in the settings file.
- `resizeEvent(self, e)`
- `restore_last_session(self, role=None)`
- `save_snapshot_csv(self, role=None)`
- `showEvent(self, e)`


## `vescentcomb.gui.pages`


## `vescentcomb.gui.pages.overview`

Overview: panels contributed by the add-ons, the bench-instrument table and the event log.

### class `OverviewPage(hub, settings, main=None)`

- `on_devices_changed(self)`
- `on_poll(self, role, d)`


## `vescentcomb.gui.plots`

Plot widget used everywhere in the GUI.

### class `BenchPlot(height=170, ylabel='', xlabel='', title='')`

- `save_csv(self, path=None)`
- `save_png(self, path=None)`
- `set_labels(self, ylabel='', xlabel='')`
- `wheelEvent(self, ev)`

### class `BenchViewBox(parent=None, border=None, lockAspect=False, enableMouse=True, invertY=False, enableMenu=True, name=None, invertX=False, defaultPadding=0.02)`

Wheel and drag only act with Ctrl held; double-click re-enables auto-range.

- `mouseDoubleClickEvent(self, ev)`
- `mouseDragEvent(self, ev, axis=None)`
- `raiseContextMenu(self, ev)`
- `wheelEvent(self, ev, axis=None)`


## `vescentcomb.gui.reference_panel`

Overview panel: which instruments use the 10 MHz (GPS) reference, and whether it is on.

### class `ReferencePanel(hub, settings, main=None)`

- `on_lost(self, role, why)` — Not connected / reconnecting / no reply: whether it is on GPS isn't known now.
- `on_poll(self, role, d)`
- `rebuild(self)`
- `set_ref(self, role, opt, on)`

### `reference_state(hub)`

{role: {input, mode, in_use}} for every declared reference user (used in data-file headers).


## `vescentcomb.gui.stall_monitor`

Freeze recorder: when the window stops responding, save what every thread is doing.

### class `StallMonitor(folder, stall_s=10.0, repeat_s=60.0, max_files=5, parent=None)`

- `dump(self, gap)` — Write every thread's stack to a file; returns its path.
- `stop(self)`

### `start(folder)`


## `vescentcomb.gui.theme`

Dark instrument theme (matches the mockups).


## `vescentcomb.gui.widgets`

Small reusable widgets + helpers that persist field values to the settings file.

### class `DiffDialog(parent, title, intro, rows, ok_text='Write checked')`

Rows (key, live, saved [, note]) with a checkbox each. ``selected()`` → keys.

- `selected(self)`

### class `EngEdit(value=0.0, unit='')`

Number entry that accepts SI suffixes (20n, 1.5u, 2e-6) and shows engineering notation. ``setValue`` from a live update doesn't overwrite text the user is typing (see ``user_editing``).

- `setValue(self, v)`
- `value(self)`

### class `Freshness(plot, pos=(52, 6))`

"updated 12 s ago" in the top-left corner of a plot that is refreshed on demand / on a timer.

- `ago(sec)`
- `mark(self)`

### class `History(window_s=3600.0, maxlen=20000)`

Trend data for the last ``window_s`` seconds (default 1 h), plus the min / max of each series since the session started (kept as two numbers, so they cost nothing however long the app runs).

- `add(self, **vals)`
- `day_label(self)`
- `extremes(self, key)` — (min, max) since the session started, or (None, None).
- `extremes_day(self, key)` — (min, max) over the last 24 h or the session, whichever is shorter.
- `extremes_hour(self, key)` — (min, max) over the data shown (the last hour).
- `series(self, key)` — (minutes before now, values) for the window — NaNs (other series' samples) removed.

### class `Inset(plot, fmt='{:.4g}', unit='')`

Small read-out in the top-left corner of a plot: min / max since the session started.

- `show_extremes(self, lo, hi)`
- `show_from(self, hist, key, extra='')` — Two lines: min / max over the last hour, and over the last 24 h or the session (shorter).

### class `LiveDoubleSpinBox(*a, **k)`


### class `LiveSpinBox(*a, **k)`


### class `LogView(max_lines=2000)`

- `add(self, tag, msg)`

### class `NumEdit(value=0.0, unit='')`

Plain number entry (no SI prefix on display) for dB, ratios, counts … Shows up to 7 significant digits.

- `setValue(self, v)`

### class `Panel(title='', right=None)`

Rounded card with a title row; add widgets to ``.body``.

- `add(self, w)`
- `add_right(self, w)`
- `set_title(self, text)`

### class `Pill(text='', state='idle')`

- `set(self, text, state='idle')`

### class `Readout(caption, value='—', big=False, unit='')`

Caption over a monospaced value.

- `set(self, value, fmt='{}', color=None)` — ``fmt`` is a format string, or ``"si:<unit>[:<scale>[:<digits>]]"`` for SI notation (value × scale shown with a prefix, e.g. "si:Hz:1e6" for a value given in MHz).
- `set_si(self, value, unit=None, digits=6, color=None)` — Value in SI notation with a prefix (12.5 MHz, 340 µW, 2.1 ns).

### class `Seg(options, current=0)`

Segmented button group. ``changed`` emits the selected index.

- `index(self)`
- `set_index(self, i, emit=False)`

### class `StepRow(num, title)`

- `set(self, status, detail='')`

### `bind(settings, key, w, default=None)`

Load the saved value into ``w`` and save every change (autosaved settings file).

### `button(text, kind='', slot=None, tip='')`

### `combo(items, current=None)`

### `confirm(parent, title, text, ok_text='Continue', danger=False)`

Yes/no question. Returns True straight away when confirmations are switched off.

### `confirm_checks(parent, title, text, checks, ok_text='Turn on')`

Confirmation that needs every checkbox ticked. Skipped when confirmations are off.

### `dspin(value=0.0, lo=-1000000000000.0, hi=1000000000000.0, decimals=4, step=0.1, suffix='')`

### `field(caption, widget)`

### `fit_time(plot)`

x-axis = the data actually held: grows from the start of the session up to the plot's maximum (1 h).

### `fmt_num(v, f='{:.4f}')`

### `grid(items, cols=3, spacing=10)`

### `hbox(*items, stretch_end=False, spacing=8)`

### `ispin(value=0, lo=0, hi=1000000000, suffix='')`

### `label(text='', kind='lbl', wrap=False)`

### `legend(plot, corner='top-right')`

A legend in a corner of a plot; curves added afterwards with name="…" appear in it.

### `mark_changed(w, changed)`

### `notice(parent, title, text)`

Information the user asked for (always shown).

### `pen(color, width=1.5, dash=False)`

### `plot(height=170, ylabel='', xlabel='', title='')`

Bench plot: auto-range, Ctrl+wheel zoom, SI-prefixed axes for SI units, right-click export.

### `refresh_every(settings, key, default_s=5, on=True)`

"Auto-refresh every [5 s ▾]": a checkbox and an interval list, both remembered. Returns (container, checkbox, combo); combo.currentData() is the interval in seconds.

### `scroll(widget)`

### `set_combo_data(c, value)`

### `set_row(t, r, values, colors=None)`

### `table(headers, rows=0, stretch_last=True)`

### `time_plot(plot, minutes=60.0, y_range=None)`

A trend plot of the last ``minutes`` at most: the x-axis follows the data (fit_time) and stops growing at ``minutes``. Optionally a fixed y range.

### `user_editing(w)`

True while the user is typing in ``w``: it has the keyboard focus and holds typed, not yet entered text. Live updates from the instruments skip such a box until Enter is pressed or focus leaves, so what is being typed isn't overwritten by the next poll.

### `vbox(*items, spacing=10, margins=(0, 0, 0, 0))`

### `vbox_widget(*items, spacing=6)`

Widgets stacked in a container widget (e.g. a caption above a plot).


## `vescentcomb.gui.windows`


## `vescentcomb.gui.windows.base`

Base for separate instrument windows (scopes, analyzers, generators, meter, SuperK).

### class `InstrumentWindow(hub, settings, main=None)`

- `add_tabs(self, main, setup_intro='', extra=())` — Main controls in a "Control" tab and every driver option in a "Setup" tab.
- `call(self, fn, on_done=None, log=None)`
- `closeEvent(self, e)`
- `connected`
- `data_path(self, stem, ext='csv')`
- `make_body(self, margins=(16, 14, 16, 16))`
- `make_toolbar(self, items=())` — Top bar: buttons (text, kind, slot) or widgets, then a connection pill + address.
- `on_devices_changed(self)`
- `on_poll(self, d)`
- `on_role_lost(self, role, why)` — This window's device dropped out: readouts show —, status pills unknown, until the next good poll.
- `save_columns(self, stem, header, columns, ask=True, meta=None)` — CSV with the bench-state header (see vescentcomb.datafile).
- `showEvent(self, e)`


## `vescentcomb.gui.worker`

One worker thread per device: a job queue plus a ~1 Hz poll.

### class `DeviceWorker(role, device, poll_s=1.0, reopen=None, on_reopen=None)`

- `call(self, fn, on_done=None, on_error=None)`
- `stop(self, safe=True, timeout=5.0, wait=True)` — Close the device in its own thread. Pending jobs are dropped first, so a backlog (or one slow call) doesn't hold up closing. ``wait=False`` returns at once with an Event set when it's closed.

### class `Hub(settings)`

All workers, the event log and the poll logger.

- `attach(self, role, device, found=None, poll_s=1.0, reopen=None, on_reopen=None)`
- `available(self, role)` — Connected, not reconnecting, and its last poll answered: its values can be shown as current.
- `call(self, role, fn, on_done=None, on_error=None, log=None)`
- `close_all(self, safe=True, timeout=2.0)` — Close every instrument in parallel and wait at most ``timeout`` seconds in total (worker threads are daemons, so one stuck on a slow port can't stop the app from exiting).
- `detach(self, role, safe=True, wait=True)` — Stop the role's worker. With ``wait=False`` the window never blocks: the returned Event is set once the instrument is closed.
- `device(self, role)`
- `emit_log(self, tag, msg)`
- `has(self, role)`
- `last(self, role)` — The role's latest poll — empty while it isn't available (disconnected, reconnecting, last poll failed), so nothing is shown or decided on old values.
- `start_logging(self, folder)`
- `stop_logging(self)`
- `why_unavailable(self, role)`


## `vescentcomb.settings`

Auto-saved settings file.

### class `Settings(path=None, autosave_delay=1.0, autosave=True)`

Dotted-key settings store with debounced atomic autosave.

- `delete(self, key)`
- `device_state(self, role)`
- `flush(self)` — Save if anything changed since the last write.
- `get(self, key, default=None)`
- `load(self)`
- `on_change(self, cb)`
- `role(self, role)`
- `save(self)` — Write now (atomic). Returns the path written.
- `save_device_state(self, role, snapshot)`
- `set(self, key, value)`
- `set_role(self, role, kind, serial, model='', address='')`
- `update(self, key, values)`

### `default_data_dir()`

Where recordings, scans and captures go unless the user picks a folder.

### `default_settings_path()`


## `vescentcomb.sigproc`

Signal processing without scipy (keeps the portable exe ~70 MB smaller).

### `brentq(f, a, b, xtol=2e-12, maxiter=200)`

Root of f in [a, b] (f(a), f(b) of opposite sign) to within xtol — bisection.

### `decimate(x, q)`

scipy.signal.decimate(x, q, zero_phase=False): 8th-order Chebyshev I low-pass as second-order sections (as scipy does), then every q-th sample.

### `detrend(x)`

scipy.signal.detrend(x) — remove the least-squares straight line.

### `fir_filter(b, x)`

scipy.signal.lfilter(b, 1, x) for 1-D x.

### `iir_filter(b, a, x)`

scipy.signal.lfilter(b, a, x) (direct form II transposed, zero initial state).

### `sos_filter(sos, x)`

scipy.signal.sosfilt(sos, x): cascaded second-order sections (direct form II transposed).

### `welch(x, fs=1.0, window='hann', nperseg=256)`

scipy.signal.welch: one-sided PSD (density), 50 % overlap, each segment's mean removed.


## `vescentcomb_addons.comb_lock`

Vescent Lock Management — FFC-100 comb locked to GPS (OPL #1 f_rep, SLICE-FPGA-II f_ceo) and the HP 8168D laser locked to the comb (OPL #2 → Brimrose AOM). The HP 8563E and the Rigol MHO5104 are there for Data collection only.

### `register(api)`


## `vescentcomb_addons.comb_lock.autotune`

Auto-tune an OPL servo filter.

### class `AutoTuner(opl, cfg, scope=None, sa=None, on_trial=None, on_log=None)`

- `apply_best(self)`
- `estimate_trials(self)`
- `locked(self)`
- `measure(self)`
- `revert(self)`
- `run(self)`
- `start_thread(self)`
- `stop(self)`

### class `Trial(gain_db, int_hz, diff_hz, clamp, score, locked)`

- `as_dict(self)`

### class `TuneConfig(metric='adev_counter', gains_db=…, int_corners_hz=…, diff_corners_hz=None, gain_clamp=None, strategy='coordinate', dwell_s=5.0, averages=4, max_trials=60, max_gain_step_db=2.0, revert_on_loss=True, scope_channel=1, band_hz=(10.0, 1000000.0))`

- `as_dict(self)`
- `from_dict(cls, d)`


## `vescentcomb_addons.comb_lock.collect`

Data collection: record chosen quantities from several instruments together, as one linked collection.

### class `Channel(key, label, unit, read, group='', default=False)`


### class `CollectConfig(role='', kind='', channels=…, average_n=1, options=…, interval_s=0.0)`


### class `Collection(items, folder, name='', interval_s=1.0, duration_s=600.0, clock=…)`

Status: ready → running → done / stopped / error.

- `actual_rate_hz(self, i)`
- `check_time(self, now=None)` — End of the sample period: the slots nobody read are missed; the collection is done.
- `due(self, i, now=None)`
- `failed(self, i, e)`
- `finish(self, status='done', detail='')`
- `finishes_at(self)`
- `open_slot(self, now, i=None)`
- `paths`
- `planned_slots(self, i=None)` — Samples planned for instrument ``i`` (None = at the collection's rate); None = until stopped.
- `progress(self, now=None)`
- `rows`
- `settings_used(self)`
- `start(self, snapshots=None, t0=None)`
- `taken(self, i, res)`
- `write_settings(self)`

### class `InstrumentRun(cfg, label='')`

One instrument's part of a running collection.

- `sample(self, dev)` — Read the chosen quantities (averaged); runs on the instrument's worker thread. For an instrument whose display polls are paused during a fast collection, the poll's quick values are read too (shared with the quantities: no extra query when they are recorded) so the screen and watchdogs stay live.

### `channels_for(kind)`

### `check_ready(items, connected)`

Why the linked collection can't start ([] = it can). Every instrument must be able to run.

### `options_for(kind)`

### `read_sample(dev, chans, average_n=1, options=None, clock=…, live=None)`


## `vescentcomb_addons.comb_lock.comb_link`

Comb state from the Vescent Comb application.

### `comb_locked(settings=None, require=True)`

For the laser lock sequence: (ok, note). ``require=False`` lets a missing comb app pass.

### `default_path()`

### `fceo_hz(settings=None)`

### `read_status(settings=None)`

The last comb status, plus ``age_s`` and ``ok_file``. ``{}``-like dict when missing.

### `status_path(settings=None)`

### `verdict(st)`

(text, kind) for a pill: ok / warn / bad / idle.


## `vescentcomb_addons.comb_lock.comb_tooth`

Which comb tooth is the laser next to?  ν_n = n·f_rep + f_ceo.

### class `Tooth(n, nu_n_hz, lambda_n_nm, offset_hz, expected_beat_hz, n_uncertainty, side, measured_beat_hz=None, laser_hz_if_above=None, laser_hz_if_below=None)`


### `laser_sigma_hz(nu_hz, accuracy_nm)`

Frequency uncertainty of a wavelength readback with ±``accuracy_nm`` absolute accuracy.

### `nearest_tooth(nu_hz, frep_hz, fceo_hz=0.0, sigma_nu_hz=None, measured_beat_hz=None)`


## `vescentcomb_addons.comb_lock.counter_offset`

Learn OPL #1's counter offset from the lock itself.

### class `CounterOffsetLearner(settings, min_locked_s=60.0, window_s=600.0)`

- `error_hz(self, d)` — Beat error vs GPS with the counter offset removed: learned if known, else the configured one.
- `is_locked(d)`
- `offset_hz`
- `raw_hz(self, d)`
- `update(self, d, now=None)` — Feed one OPL #1 poll; returns the learned offset (Hz) or None.


## `vescentcomb_addons.comb_lock.drift_recal`

Daily OPL #1 drift recalibration: target +8 Hz, wait 3 s, back to the target.

### `due(now, last_date, hhmm='06:00')`

True when the daily recalibration should run now: at/after the set time, inside the window, and not already done today (last_date = ISO date of the last run).

### `next_run(now, last_date, hhmm='06:00')`

### `recalibrate(opl1, nudge_hz=8.0, wait_s=3.0)`

+nudge, wait, back to the target (checked); returns the target in MHz.


## `vescentcomb_addons.comb_lock.features`

What this bench uses. The laser lock is judged from the OPL #2 itself: the oscilloscope (Rigol MHO5104) and the spectrum analyzer (HP 8563E) are used by Data collection only (no capability, so no other feature offers them). SCOPE_ENABLED stays False: it would bring back the old scope features of the laser lock.


## `vescentcomb_addons.comb_lock.ffc100`

Vescent FFC-100 fiber frequency comb (USB serial, CR LF, ASCII).

### class `FFC100(port=None, baudrate=115200, timeout=2.0, ser=None)`

- `amp_current(self)`
- `amp_temp(self)`
- `amp_temp_error(self)`
- `cav_setpoint(self)`
- `cav_temp(self)`
- `cav_temp_error(self)`
- `close(self)`
- `dc_bias_setpoint(self)`
- `get_state(self)`
- `get_state_name(self)`
- `identify(self)`
- `idn(self)`
- `laser_on(self)`
- `mode_locked(self)` — MODELOK? ON *and* the laser is on (MSTRCTL 2): with the laser off the comb can still report the last MODELOK state.
- `osc_current(self)`
- `osc_temp(self)`
- `osc_temp_error(self)`
- `poll(self)` — Fast status read used by the GUI at ~1 Hz. Defaults to snapshot().
- `pzt_mode(self)`
- `pzt_output_voltage(self)`
- `query(self, cmd)`
- `query_float(self, cmd)`
- `query_int(self, cmd)`
- `query_value(self, cmd)`
- `safe_state(self)` — The comb is left as it is: shutting it down is a deliberate act.
- `ser`
- `set_cav_setpoint(self, deg_c)`
- `set_dc_bias_setpoint(self, volts)` — Keep at 0 V while a SLICE is locking — bias adds onto the PZT output.
- `set_pzt_gain(self, x10)`
- `set_pzt_mode(self, code)`
- `set_slow_servo(self, on)`
- `set_slow_servo_gain(self, db)`
- `set_slow_servo_offset(self, v)`
- `set_state(self, n, force=False)`
- `shutdown(self, wait_s=0.5)` — LASER ON -> STANDBY -> OFF, never a direct OFF while lasing.
- `slow_servo(self)`
- `slow_servo_gain(self)`
- `slow_servo_offset(self)`
- `slow_servo_on(self)`
- `snapshot(self)`
- `standby(self)`
- `value(raw, cmd)`
- `version(self)`


## `vescentcomb_addons.comb_lock.gps_lock`

Comb lock sequence: f_ceo first on the SLICE-FPGA-II, then f_rep to GPS.

### class `Aborted(…)`


### class `LockFault(problems, where)`

A lock that was good is no longer good (checked after every step).


### class `LockParams(counter_offset_hz=31.0, window_hz=8.0, cav_settle_mk=1.0, poll_s=3.0, confirm_dwell_s=10.0, post_servo_wait_s=10.0, max_excursion_c=1.0, max_steps=200, settle_timeout_s=180.0, step_table=…, fceo_max_phase_rad=1.5, fceo_retries=3, dac0_max_frac=0.15, fceo_retry_wait_s=30.0, opl1_check_range=True, opl1_rail_margin_frac=0.05, dac0_near_frac=0.8, check_pzt=False, pzt_min_v=2.0, pzt_max_v=58.0, relock_tries=3, refresh_target=True, fpga_config_path='', standby_wait_s=20.0, modelock_timeout_s=180.0, pzt_mode_lock=2, refresh_nudge_hz=8.0, refresh_wait_s=3.0, relock_wait_s=10.0, ask_before_fpga_write=True, dry_run=False)`

- `as_dict(self)`
- `from_dict(cls, d)`
- `step_for(self, err_hz)`

### class `LockSequence(devices, params=None, fpga_profile=None, on_step=None, on_log=None, on_sample=None, ask=None)`

Run with ``seq.run()`` (blocking) or ``seq.start()`` (thread).

- `pause(self)`
- `paused`
- `resume(self)`
- `run(self)`
- `start(self)`
- `stop(self)`
- `thread_alive(self)`

### class `LockWatchdog(devices, params, run_sequence, on_log=None, on_state=None, period_s=5.0, lost_s=10.0, max_per_hour=6, watch=None, dac0_immediate=True)`

Watches the f_ceo lock and the GPS OPL #1 lock after the sequence has locked them.

- `running`
- `start(self)`
- `stop(self)`

### class `StepState(id, title, status='wait', detail='')`


### `lock_problems(d, p, want)`

What is wrong with the locks in ``want`` (fceo / opl1 / slow) right now. Empty list = all good.

### `opl1_problems(opl1, p)`

OPL #1 with its servo on: error inside the lock range, PLL output not on / near a rail.

### `recover(d, p, kinds, log, sleep=…)`

Put things back so the lock sequence can run again.


## `vescentcomb_addons.comb_lock.hp8168`

HP / Agilent 8168D and 8168E tunable laser sources (GPIB, SCPI-like).

### class `HP8168(resource=None, model=None, inst=None, timeout_ms=15000)`

- `check_errors(self)`
- `clear(self)`
- `close(self)`
- `get_am_frequency(self)`
- `get_am_source(self)`
- `get_am_state(self)`
- `get_power_w(self)`
- `get_wavelength_nm(self)`
- `identify(self)`
- `options(self)` — Without the optical attenuator (option 003 in *OPT?) its three settings aren't offered: they never reply.
- `output_is_on(self)`
- `output_off(self)`
- `output_on(self, confirm=True)` — Laser current on. (``confirm`` is accepted for older scripts and ignored.)
- `poll(self)` — Fast status read used by the GUI at ~1 Hz. Defaults to snapshot().
- `reset(self)`
- `safe_state(self)` — Put the instrument in a state that is safe to walk away from.
- `self_test(self)`
- `set_am_frequency(self, hz)`
- `set_am_source(self, code)`
- `set_am_state(self, on)`
- `set_coherence_control(self, on)`
- `set_frequency_thz(self, thz)`
- `set_power_dbm(self, dbm)`
- `set_power_uw(self, uw)`
- `set_power_w(self, watts)`
- `set_wavelength(self, wl_nm)`
- `set_wavelength_nm(self, wl_nm)`
- `snap(self, wl_nm)`
- `snapshot(self)`
- `status(self)`
- `step(self, n_steps=1)`
- `stepped_sweep(self, start_nm, stop_nm, step_nm, dwell_s=0.5, callback=None, stop_event=None, confirm=True)` — Software step + dwell. Output on at start, always off at the end.


## `vescentcomb_addons.comb_lock.hp8563e`

HP / Agilent 8563E spectrum analyzer (GPIB, HP proprietary commands).

### class `HP8563E(resource=None, inst=None, timeout_ms=30000, sweep_timeout_s=120)`

- `amplitude_unit(self)`
- `clear(self)`
- `close(self)`
- `configure(self, center_hz=None, span_hz=None, ref_dbm=None, rbw_hz=None, vbw_hz=None, atten_db=None, sweep_time_s=None)`
- `continuous(self)`
- `ext_ref(self)`
- `fetch_trace(self, trace='TRA')`
- `get_scale(self)`
- `identify(self)`
- `marker_at(self, f_hz)`
- `markers_off(self)`
- `next_peak(self)`
- `peak_search(self)`
- `poll(self)` — Fast status read used by the GUI at ~1 Hz. Defaults to snapshot().
- `qf(self, cmd)`
- `reset(self)`
- `set_averaging(self, count=10, enable=True)`
- `set_center_hz(self, f)`
- `set_detector(self, mode='POS')`
- `set_ext_ref(self, on)`
- `set_rbw_hz(self, f)`
- `set_ref_dbm(self, d)`
- `set_scale(self, scale='log', db_per_div=10)` — 'log' → LG n dB/div with dBm; 'lin' → LN with watts (traces then come back in W).
- `set_span_hz(self, f)`
- `set_start_stop(self, a, b)`
- `set_trace_mode(self, mode='CLRW', trace='TRA')`
- `set_vbw_hz(self, f)`
- `settings(self)`
- `single_sweep(self)`
- `snapshot(self)`
- `stitched_sweep(self, start_hz, stop_hz, resolution_hz=None, total_points=None, rbw_hz=None, vbw_hz=None, stop_event=None, progress=None)`
- `sweep_and_fetch(self, trace='TRA')`
- `w(self, cmd)`
- `write_option(self, key, value=None, readback=True)`


## `vescentcomb_addons.comb_lock.hp8563e_sim`

Simulated HP 8563E for Laser Lock: shows the laser↔comb beat (narrow when OPL #2 is locked).

### class `HP8563EModel(world)`

- `handle(self, c)`

### `install(world)`


## `vescentcomb_addons.comb_lock.laser_setpoints`

Laser wavelength / power working range for the comb lock, and "fields follow the laser".

### class `FieldPull(*widgets)`

Decides when the entry fields may be refreshed from the laser.

- `clear(self)` — After Set: follow the laser again straight away.
- `free(self)`

### `apply(laser, changes)`

### `check(wl_nm, power_w)`

{"wavelength_nm": (now, proposed), "power_w": (now, proposed)} for whatever is out of range.

### `describe(changes)`


## `vescentcomb_addons.comb_lock.laser_sim`

Simulator for the laser side: HP 8168D on GPIB2::2, SLICE-OPL #2 on COM11; for data collection only the HP 8563E on GPIB0::18 and the Rigol MHO5104 on USB.

### class `HP8168Model(model='HP8168D', serial='3610G00108')`

- `handle(self, c)`

### class `OPL2Model(world, laser)`

SLICE-OPL #2 on the laser beat, with drift and invert hops (see the module docstring).

- `handle(self, cmd)`
- `k(self)`
- `nu(self)`
- `update_lock(self)`
- `v_for(self, m, nu)`
- `vc(self)`

### `install(world)`


## `vescentcomb_addons.comb_lock.laser_stability`

Laser stability: the OPL #2 lock watchdog.

### class `Opl2Watchdog(params=None, clock=…)`

Pure logic; the page calls :meth:`check` every ``check_s`` with the latest poll and the hop phase.

- `check(self, d, t_data, hop_phase='locked', relocking=False)` — One check. Returns "relock" when the page should relock, else None. ``state`` / ``last_detail`` describe the result for the display.

### class `WatchdogParams(enabled=False, check_s=0.5, act_after_s=5.0, hop_grace_s=20.0, relock=True, max_per_hour=6, stale_s=3.0)`



## `vescentcomb_addons.comb_lock.opl2_drift`

OPL #2 laser drift over the last 24 h, as in the analysis cell of Combined_with_hops.ipynb.

### class `DriftHistory(folder=None, keep_s=86400.0, every_s=1.0, flush_s=30.0, clock=…, since=0.0)`

- `add(self, hop, d)` — One OPL #2 poll (``d``) with the hop controller's state after it. Returns True if a sample was kept.
- `arrays(self)`
- `clear(self, since)` — Clear data (a mark: the start of a run or a change): the plots start again from now. The CSV files keep everything; only what is shown and read back starts at ``since``.
- `drift_series(self, gap_s=None)` — [(segment, t, drift_mhz)] — NaN between samples more than ``gap_s`` apart (unlocks, app closed).
- `flush(self)`
- `group_steps(self)` — Group (MHz) as a step line: only the change points, each held until the next.
- `load(self)` — The last ``keep_s`` from yesterday's and today's files.
- `new_segment(self)` — The hop controller was reset (Lock / relock): group bookkeeping restarts, so does the drift.
- `unlocked_spans(self, merge_s=None)` — [(t_start, t_end)] while not locked; spans closer than ``merge_s`` are merged.


## `vescentcomb_addons.comb_lock.opl_hop`

OPL #2 invert hops: keep the laser locked while it drifts further than the AOM can follow.

### class `HopController(params=None, on_event=…, clock=…, wall=…)`

- `dv50(self, lo, hi)`
- `group_change(self, dv, k, lo, hi)` — PLL jump → group change: a jump up of one ΔV50 = one group down (−50 MHz), as at the lower rail. Lock points alternate in polarity, so after k inverts the number of 50 MHz steps has the parity of k.
- `params_dict(self)`
- `rails(self, pll_min=None, pll_max=None)`
- `reset(self, invert=None)`
- `summary(self)`
- `update(self, d)` — Feed one OPL #2 poll (servo_on, error_v, pll_out_v, lock_range, pll_min, pll_max, pll_invert). Returns the actions to carry out: [("invert", True/False)].

### class `HopEvent(t, kind, text, segment, group, data)`

- `row(self)`

### class `HopParams(auto_hop=True, use_pll_limits=False, rail_lo_v=1.57, rail_hi_v=8.44, hop_margin_v=0.5, aom_range_mhz=100.0, hop_mhz=50.0, relock_confirm=1, hop_blank_s=0.3, relock_timeout_s=3.0, max_invert_tries=5, try_reset_s=3.0, hop_cooldown_s=3.0, new_segment_after_s=30.0)`

- `dv50_expected(self, lo, hi)`

### `gname(seg, g)`


## `vescentcomb_addons.comb_lock.overview`

Cards for the Overview page (comb and laser side).

### class `CounterOffset(hub, settings, main=None)`

No plot: keeps learning the OPL #1 counter offset while it is locked (used by the lock sequence, the watchdog and the top-bar pill). The comb lock trend plots that used to be here were removed.

- `on_poll(self, role, d)`
- `setVisible(self, visible)`

### class `FFCCard(hub, settings, main=None)`

- `transform(self, d)`

### class `FPGACard(hub, settings, main=None)`

- `transform(self, d)`

### class `LaserCard(hub, settings, main=None)`

- `transform(self, d)`

### class `OPL1Card(hub, settings, main=None)`

- `transform(self, d)`

### class `OPL2Card(hub, settings, main=None)`

- `transform(self, d)`


## `vescentcomb_addons.comb_lock.rail_relock`

Engage and relock the OPL #2 servo when the beat may be above *or* below the comb tooth.

### `engage(opl, log=…, rail_s=2.0, invert_wait_s=2.0, sleep=…, check=…, poll_s=0.2)`

Servo ON; invert the PLL once if it rails for more than ``rail_s``. True = holding off the rails.

### `rail_state(out, lo, hi, margin=0.02)`

"low" / "high" when the PLL output sits on a rail, "" when off the rails, None if unreadable.

### `railed_for(opl, seconds, sleep=…, poll_s=0.2, check=…)`

True if the PLL output is on a rail for the whole of ``seconds`` (any sample off the rails → False).

### `read_rail(opl)`

### `relock(opl, log=…, off_wait_s=5.0, rail_s=2.0, invert_wait_s=2.0, sleep=…, check=…, poll_s=0.2)`

Servo OFF, wait ``off_wait_s``, then engage (with the invert step).


## `vescentcomb_addons.comb_lock.rigol_mho5104`

Rigol MHO5104 oscilloscope (USB-TMC, SCPI).

### class `RigolMHO5104(resource=None, inst=None, timeout_ms=5000)`

- `arm_and_wait(self, timeout_s=20)` — :SINGle, then require the status to LEAVE stop before waiting for it.
- `autorange_displayed(self, fill_divisions=6.0)` — Auto V/div on every displayed channel; returns {channel: V/div}.
- `autorange_vertical(self, channel=1, fill_divisions=6.0, passes=4, coarse=True)` — Adjust V/div so Vpp fills ~6 of 8 divisions (from the monitor notebook).
- `autoscale(self)` — MHO5000: :AUToset (:AUToscale is not defined on this series).
- `capture(self, channel=1, max_points=None)` — Generic "scope" capability: CH<n> -> (t_s, v_V); leaves the scope running. At most ``max_points`` (1 M by default) so a deep memory setting can't stall the link.
- `capture_channels(self, channels, points=None, fmt='WORD')` — Capture several channels from ONE stopped acquisition (shared time axis).
- `capture_waveform(self, channel=1, points=None, fmt='WORD', chunk_points=1000000, resume=False)` — Read CH<n> from deep memory. Returns (t_s, v_V, preamble).
- `channel_display(self, n, on)`
- `check_errors(self)`
- `clear_display(self)`
- `close(self)`
- `cursor_item(self)`
- `cursor_mode(self, mode='MAN')`
- `ext_ref(self)`
- `force_trigger(self)`
- `get_acquire(self)`
- `get_all_channels(self)`
- `get_awg(self)`
- `get_channel(self, n)`
- `get_math(self, math_n)`
- `get_timebase(self)`
- `get_trigger(self)`
- `identify(self)`
- `math_display(self, math_n, on)`
- `measure(self, item, channel=1)`
- `measure_all(self, channel=1, items=None)`
- `option_query(self, cmd)`
- `option_write(self, cmd)`
- `plan_nyquist(freq_hz, mdepth=100000)` — Same arithmetic as scope_setup_for_nyquist() in the notebook.
- `poll(self)` — Kept to one query: anything more is read when a window asks for it.
- `q(self, cmd, timeout_ms=None)`
- `qf(self, cmd, timeout_ms=None)`
- `read_preamble(self)`
- `recover(self)`
- `reset(self)`
- `run(self)`
- `save_waveform(self, path, channels=(1,), points=None, fmt='WORD')`
- `screen_capture(self, channels)` — What the screen shows right now (:WAVeform:MODE NORMal, BYTE): small, quick, and the scope keeps running. Returns {channel: (t_s, v_V)}.
- `screenshot(self, path)`
- `screenshot_bytes(self)` — Returns PNG bytes (BMP if Pillow is missing).
- `set_acquire(self, acq_type='NORM', averages=4, mdepth=None)`
- `set_acquire_type(self, t)`
- `set_awg_frequency(self, hz)`
- `set_awg_function(self, func='SIN')`
- `set_channel(self, n, scale_v=None, offset_v=None, coupling=None, bwlimit=None, probe=None, impedance=None, unit=None, invert=None, display=None)`
- `set_ext_ref(self, on)` — Rear 10 MHz REF IN on/off (Utility → EXT 10M IN).
- `set_math(self, math_n=1, operator='ADD', source1='CHAN1', source2='CHAN2', scale=1.0, offset=0.0, display=True, fft_center_hz=None, fft_window='HANN', fft_unit='DB')`
- `set_math_fft_center(self, math_n, center_hz)`
- `set_math_fft_span(self, span_hz, mdepth=None)` — FFT span = MDEPth / (timebase × 20); sets the timebase to get it.
- `set_memory_depth(self, n)`
- `set_ref_clock(self, mode)` — CINP (use the external 10 MHz), COUT (output the internal one) or OFF.
- `set_timebase(self, scale_s, offset_s=0.0, mode='MAIN')`
- `set_timebase_offset(self, off_s)`
- `set_timebase_scale(self, scale_s)`
- `set_trigger_edge(self, source='CHAN1', slope='POS', level_v=0.0, sweep='AUTO', coupling='DC', holdoff_s=8e-09)`
- `set_trigger_pulse(self, source='CHAN1', when='GRE', width_s=1e-06, level_v=0.0, sweep='AUTO')`
- `setup_for_nyquist(self, freq_hz, channel=1, mdepth=100000, coupling='DC', probe=1, trigger_level_v=0.0, trigger_slope='POS')`
- `single(self)`
- `snapshot(self)`
- `status(self)`
- `stop(self)`
- `trigger_status(self)`
- `w(self, cmd, quiet=False)`
- `wait_trigger(self, timeout_s=10)`

### `build_options()`


## `vescentcomb_addons.comb_lock.scope_owner`

Who may use the Rigol right now: the Rigol window, or one OPL #2 / Laser lock feature — never both.

### `acquire(name, wait_s=0.0)`

Take the scope for a feature. False while the Rigol window is open (or another feature holds it longer than ``wait_s``). The same name may acquire again (counted).

### `blocked_reason(name='')`

'' when ``name`` could take the scope now, otherwise why not.

### `owner()`

### `release(name)`

### `reset()`

Tests only.

### `set_window_open(on)`

### `subscribe(cb)`

### `unsubscribe(cb)`

### `window_has_scope()`

The Rigol window is open and no feature is still holding the scope.

### `window_open()`


## `vescentcomb_addons.comb_lock.scope_sim`

Simulated Rigol MHO5104 oscilloscope (USB) for data collection: channels, timebase, trigger, measurements (:MEASure:ITEM?) and waveforms — CH1 the comb's in-loop phase noise, CH2 the laser–comb beat.

### class `RigolModel(world)`

- `binary(self, cmd)`
- `handle(self, c)`
- `srate(self)`

### `install(world)`


## `vescentcomb_addons.comb_lock.sim`

Simulator for this add-on: models answer the same commands as the real instrument.

### class `FFCModel(world)`

- `cav_temp(self)`
- `handle(self, cmd)`

### class `OPLModel(world, serial, target_mhz, has_beat=True, pll=(0.0, 10.0, 5.0))`

- `handle(self, cmd)`
- `servo_quality(self)` — Lock lost above about -43 dB gain (used by the auto-tune simulation).
- `true_beat_hz(self)`
- `update_lock(self)`

### `install(world)`

FFC-100 on COM3, OPL #1 on COM4, SLICE-FPGA-II (the package's own TCP stand-in).

### `make_fpga_simulator()`

The package's own SLICE-FPGA-II stand-in (real TCP protocol on 127.0.0.1), with in-loop frequency noise scaled so a locked f_ceo integrates to ~0.4 rad like the real box.


## `vescentcomb_addons.comb_lock.slicefpga`

SLICE-FPGA-II (Red Pitaya / Zynq): Device wrapper around ``vescentcomb_addons.comb_lock.fpga``.

### class `SliceFPGA(host='192.168.0.150', impl=None, mac='', port=5000, config=None, f_ext=20000000.0)`

- `apply_differences(self, rows, allow_unlock=False)` — Write the profile value for each row, then read back. Relocks what it unlocked.
- `attach(self)` — Read-only reconnect: reads clock, references, DAC offsets, loop gains. Writes nothing.
- `close(self)`
- `compare(self, profile, rel_tol=0.002)` — Box vs profile. Returns rows {key, box, profile, lock_affecting}. Unknown keys are skipped.
- `dac_position(self, dac=0)` — DAC output now: volts, the output limits, and |V − 0 V| as a fraction of the full range (0 = centered, 0.5 = at a rail when the limits are symmetric).
- `filter_band(self, loop='ceo', level_db=-3.0)` — (low, centre, high) of the DDC pass band in Hz, from the firmware's filter model.
- `filter_response(self, loop='ceo', n=2001)` — (frequencies Hz, response dB relative to the reference) of the DDC filter, from the firmware's model — the curve the pass band is cut from.
- `frequency_noise(self, loop='ceo')` — (f, S_nu [Hz²/Hz], S_phi [rad²/Hz]) of the in-loop beat, as the Vescent GUI plots it.
- `fs`
- `identify(self)`
- `integrated_phase(self, loop='ceo', f_max=None, max_age_s=0.0)` — RMS phase (rad) of the in-loop beat, ∫S_phi from the first bin to f_max (default: Integration_limit in the XML, 5 MHz).
- `iq(self, loop='ceo', n=16384, max_points=2000)` — Baseband IQ of the loop's input: ADC samples mixed with the DDC reference frequency, low-passed (boxcar ≈ 7 MHz) and decimated. Returns (I, Q, f_ref) in units of ADC full scale.
- `is_locked(self, loop='ceo')`
- `load_config(self, path)` — Use another Vescent XML parameter file for the next push_config().
- `lock(self, loop='ceo')`
- `lock_and_verify(self, loop='ceo', max_phase_rad=1.5, tries=3, settle_s=2.0, retry_wait_s=30.0, sleep=…)` — Lock (if open), then check integrated phase. Retries ``retry_wait_s`` apart; returns (ok, phase).
- `poll(self)` — Fast status read used by the GUI at ~1 Hz. Defaults to snapshot().
- `program_fpga(self, confirm=False)` — Reload the bitstream (volatile). Config must be pushed again afterwards.
- `push_config(self, clock=('external', 20000000.0), confirm=False)` — Rewrites every register and ramps the 100 V boost converter. Unlocks both loops.
- `push_config_file(self, path=None, clock=('external', 20000000.0))` — Reload the XML from disk (attach copies the box's values — zeros on a blank box — into the in-memory config) and push it. Rewrites every register and ramps the 100 V boost converter.
- `read_counters(self)` — Zero-dead-time counters: ceo_err_Hz / opt_err_Hz are lock frequency errors.
- `safe_state(self)` — Nothing to switch off: the loops are meant to keep running without the PC.
- `set_dac0_center(self)` — Manual DAC0 offset to 0 V (center), used before relocking f_ceo.
- `set_value(self, key, value, allow_unlock=False)`
- `settings(self)`
- `snapshot(self)`
- `spectrum(self, adc=0, n=16384, averages=1)` — ADC spectrum 0 – fs/2 in dBFS (Hann window, averaged).
- `start_monitor(self, csv_dir, period_s=0.25)`
- `status(self)`
- `stop_monitor(self)`
- `unconfigured(self, loop='ceo')` — Why this loop looks unconfigured ("" if it doesn't): after a power-up the box runs with zeros — DDC reference 0 Hz and/or P, I, D gains all 0 — until a config is pushed.
- `unlock(self, loop='ceo', ramp=True)` — ``ramp`` moves the manual DAC offset to where the lock sat (as the Vescent GUI does).

### `discover(timeout=1.5)`

UDP broadcast on 1952, replies on 1953 (the package's own discovery).


## `vescentcomb_addons.comb_lock.sliceopl`

Vescent SLICE-OPL offset phase lock (USB serial, CR, ASCII).

### class `SliceOPL(port=None, baudrate=115200, timeout=1.0, ser=None)`

- `beat_error_hz(self, counter_offset_mhz=0.0)` — (target - offset - measured) in Hz. Positive = beat is LOW.
- `close(self)`
- `command(self, cmd)`
- `dds_auto(self)`
- `disable_cp(self)`
- `flash_identify(self, cycles=3, period_s=0.4)` — Blink the front-panel backlight so you can see which box this is.
- `get_aux_bias(self)`
- `get_aux_enabled(self)`
- `get_aux_gain(self)`
- `get_aux_invert(self)`
- `get_aux_max(self)`
- `get_aux_min(self)`
- `get_aux_target(self)`
- `get_backlight(self)`
- `get_bn_max(self)`
- `get_dds_freq(self)`
- `get_dds_internal(self)`
- `get_dds_raw(self)`
- `get_dds_ref_freq(self)`
- `get_diff_corner(self)`
- `get_ext_ref_bw(self)`
- `get_front_in_a(self)`
- `get_front_in_b(self)`
- `get_front_out1(self)`
- `get_front_out2(self)`
- `get_front_out2_mux(self)`
- `get_gain_clamp(self)`
- `get_integrator_corner(self)`
- `get_integrator_hold(self)`
- `get_lock_range(self)`
- `get_m1(self)`
- `get_m2(self)`
- `get_n1(self)`
- `get_n2(self)`
- `get_pfd_uses_dds(self)`
- `get_pll_bias(self)`
- `get_pll_gain(self)`
- `get_pll_invert(self)`
- `get_pll_max(self)`
- `get_pll_min(self)`
- `get_ramp(self)`
- `get_ramp_adc_gain(self)`
- `get_ramp_channel(self)`
- `get_ramp_freq(self)`
- `get_ramp_points(self)`
- `get_ramp_range(self)`
- `get_rear_mux(self)`
- `get_servo(self)`
- `get_target_beatnote(self)`
- `get_trigger_in(self)`
- `get_trigger_out(self)`
- `get_volume(self)`
- `has_beat(self, min_mhz=1.0)`
- `identify(self)`
- `idn(self)`
- `integrator_hold(self, on)`
- `poll(self)` — Fast status read used by the GUI at ~1 Hz. Defaults to snapshot().
- `query(self, cmd)`
- `query_float(self, cmd)`
- `query_int(self, cmd)`
- `query_value(self, cmd)`
- `read_all_voltages(self)`
- `read_beatnote(self)`
- `read_reference(self)`
- `read_voltage(self, channel)`
- `refresh_target(self, nudge_hz=8.0, wait_s=3.0)` — Re-program the target: target + nudge, wait, target again, wait, then check the read-back. Bench fix (OPL #1, after a week locked): the lock had drifted several MHz and relocking didn't help, but changing 100 MHz → 100.000008 MHz → 100 MHz did. Returns the target (MHz).
- `reset(self)`
- `safe_state(self)` — Servo state is left alone: dropping a lock on disconnect would be worse.
- `ser`
- `servo_on(self)`
- `set_aux_bias(self, volts)`
- `set_aux_enabled(self, on)`
- `set_aux_gain(self, g)`
- `set_aux_invert(self, on)`
- `set_aux_max(self, volts)`
- `set_aux_min(self, volts)`
- `set_aux_target(self, volts)`
- `set_backlight(self, level)`
- `set_bn_max(self, mhz)`
- `set_dds_freq(self, mhz)`
- `set_dds_internal(self, on)`
- `set_dds_raw(self, raw)`
- `set_dds_ref_freq(self, mhz)`
- `set_diff_corner(self, hz)`
- `set_ext_ref_bw(self, mhz)`
- `set_front_in_a(self, on)`
- `set_front_in_b(self, on)`
- `set_front_out1(self, on)`
- `set_front_out2(self, on)`
- `set_front_out2_mux(self, val)`
- `set_gain_clamp(self, on)`
- `set_integrator_corner(self, hz)`
- `set_lock_range(self, volts)`
- `set_m1(self, val)`
- `set_m2(self, val)`
- `set_n1(self, val)`
- `set_n2(self, val)`
- `set_pfd_uses_dds(self, on)`
- `set_pll_bias(self, volts)`
- `set_pll_gain(self, db)`
- `set_pll_invert(self, on)`
- `set_pll_limits(self, vmin, vmax, bias=None)` — Set min/max (and optionally bias) in an order that never violates min<max.
- `set_pll_max(self, volts)`
- `set_pll_min(self, volts)`
- `set_ramp(self, on)`
- `set_ramp_adc_gain(self, mode)`
- `set_ramp_channel(self, ch)`
- `set_ramp_freq(self, hz)`
- `set_ramp_points(self, n)`
- `set_ramp_range(self, volts)`
- `set_rear_mux(self, val)`
- `set_servo(self, on)`
- `set_target_beatnote(self, mhz)`
- `set_trigger_in(self, mode)`
- `set_trigger_out(self, mode)`
- `set_volume(self, level)`
- `snapshot(self)`
