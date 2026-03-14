import omni.ext
import omni.ui as ui
from com.ov.core.service import get_orbit_service
from .teleop import TeleopController


class OrbitTeleopExtension(omni.ext.IExt):
    def on_startup(self, ext_id: str):
        self._svc = get_orbit_service()
        self._controller = None
        self._build_ui()
        print("[OrbitTeleop] started")

    def on_shutdown(self):
        if self._controller:
            self._controller.destroy()
            self._controller = None
        if self._win:
            self._win.visible = False
            self._win = None
        print("[OrbitTeleop] shutdown")

    def _on_viz_toggle(self, model):
        from com.ov.controls.visualizer import (
            set_live_update_enabled, remove_all_orbit_paths, draw_orbit_path
        )
        enabled = model.get_value_as_bool()
        set_live_update_enabled(enabled)
        if enabled:
            # draw all registered bodies, not just the teleop target
            for path in self._svc.list_bodies():
                b = self._svc.get_body(path)
                if b:
                    draw_orbit_path(
                        prim_path=path,
                        attractor_path=b.attractor_path,
                        mu=b.mu,
                        r0=b.r,
                        v0=b.v,
                        dt_sim=b.dt_sim,
                    )
        else:
            remove_all_orbit_paths()

    def _build_ui(self):
        self._win = ui.Window("Orbit Teleop", width=340, height=260)
        self._target_model = ui.SimpleStringModel("/World/Cube_01")
        self._mag_model = ui.SimpleFloatModel(2.0)
        self._viz_model = ui.SimpleBoolModel(False)
        self._status_label = None
        self._thrust_label = None

        with self._win.frame:
            with ui.VStack(spacing=6):
                with ui.HStack():
                    ui.Label("Target prim", width=100)
                    ui.StringField(model=self._target_model)
                with ui.HStack():
                    ui.Label("Thrust mag", width=100)
                    ui.FloatField(model=self._mag_model)

                ui.Button("Set Target", clicked_fn=self._on_set_target)

                ui.Separator()

                with ui.HStack():
                    ui.Button("Arm", clicked_fn=self._on_arm)
                    ui.Button("Disarm", clicked_fn=self._on_disarm)
                
                # ui.Separator()

                # with ui.HStack():                          
                #     ui.CheckBox(model=self._viz_model)
                #     ui.Label("Live orbit path", width=120)
                # self._viz_model.subscribe_value_changed_fn(self._on_viz_toggle)

                ui.Separator()

                with ui.HStack():
                    self._status_label = ui.Label("status: --")
                with ui.HStack():
                    self._thrust_label = ui.Label("thrust: --")


                ui.Button("Refresh Status", clicked_fn=self._on_refresh)

    def _on_set_target(self):
        path = self._target_model.get_value_as_string()
        mag = float(self._mag_model.get_value_as_float())
        if self._controller:
            self._controller.destroy()
        self._controller = TeleopController(self._svc, path, mag)
        self._controller.on_thrust_changed = self._on_thrust_changed
        self._on_refresh()

    def _on_thrust_changed(self, ax, ay, az):
        if self._thrust_label:
            self._thrust_label.text = f"thrust: ({ax:.2f}, {ay:.2f}, {az:.2f})"

    def _on_arm(self):
        if self._controller:
            self._controller._arm()
        self._on_refresh()

    def _on_disarm(self):
        if self._controller:
            self._controller._disarm()
        self._on_refresh()

    def _on_refresh(self):
        if not self._controller:
            self._status_label.text = "status: no controller"
            return

        armed = self._controller._armed
        self._status_label.text = f"status: {'ARMED' if armed else 'disarmed'}"

        path = self._controller._path
        b = self._svc.get_body(path)
        if b:
            self._thrust_label.text = f"thrust: ({b.thrust[0]:.2f}, {b.thrust[1]:.2f}, {b.thrust[2]:.2f})"
        else:
            self._thrust_label.text = "thrust: body not found"
