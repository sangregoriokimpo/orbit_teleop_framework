import carb.input
import omni.kit.app
import omni.appwindow


THRUST_MAG = 2.0

# key -> (axis index, sign)  — all in attractor-relative frame
_KEY_MAP = {
    carb.input.KeyboardInput.I: (1,  1.0),  # +Y
    carb.input.KeyboardInput.K: (1, -1.0),  # -Y
    carb.input.KeyboardInput.J: (0, -1.0),  # -X
    carb.input.KeyboardInput.L: (0,  1.0),  # +X
    carb.input.KeyboardInput.O: (2,  1.0),  # +Z
    carb.input.KeyboardInput.U: (2, -1.0),  # -Z
}


class TeleopController:
    def __init__(self, svc, prim_path: str, thrust_mag: float = THRUST_MAG):
        self._svc = svc
        self._path = prim_path
        self._mag = thrust_mag
        self._armed = False
        self._t_was_held = False

        self._iface = carb.input.acquire_input_interface()
        self._kbd = omni.appwindow.get_default_app_window().get_keyboard()  
        self.on_thrust_changed = None

        self._sub = (
            omni.kit.app.get_app()
            .get_update_event_stream()
            .create_subscription_to_pop(self._on_update)
        )
        print(f"[TeleopController] ready on {prim_path} — Shift+T to arm/disarm")
    def destroy(self):
        if self._sub:
            self._sub.unsubscribe()
            self._sub = None
        if self._armed:
            self._disarm()

    # ------------------------------------------------------------------ #

    def _arm(self):
        self._armed = True
        print("[TeleopController] ARMED")

    def _disarm(self):
        self._armed = False
        self._svc.clear_thrust(self._path)
        print("[TeleopController] disarmed")

    def _on_update(self, _e):
        shift_held = (
            self._iface.get_keyboard_value(self._kbd, carb.input.KeyboardInput.LEFT_SHIFT) > 0.5 or
            self._iface.get_keyboard_value(self._kbd, carb.input.KeyboardInput.RIGHT_SHIFT) > 0.5
        )
        t_held = self._iface.get_keyboard_value(self._kbd, carb.input.KeyboardInput.T) > 0.5

        if t_held and shift_held and not self._t_was_held:
            if self._armed:
                self._disarm()
            else:
                self._arm()
        self._t_was_held = t_held and shift_held

        if not self._armed:
            return
        
        b = self._svc.get_body(self._path)
        if b is None:
            print(f"[TeleopController] body not found: {self._path}")
            return

        # for key, (axis, sign) in _KEY_MAP.items():
        #     val = self._iface.get_keyboard_value(self._kbd, key)
        #     if val > 0.0:
        #         print(f"[Teleop] key {key} = {val}")

        ax, ay, az = 0.0, 0.0, 0.0
        for key, (axis, sign) in _KEY_MAP.items():
            if self._iface.get_keyboard_value(self._kbd, key) > 0.5:
                if axis == 0:   ax += sign * self._mag
                elif axis == 1: ay += sign * self._mag
                elif axis == 2: az += sign * self._mag

        # print(f"[Teleop] armed={self._armed} thrust=({ax:.2f},{ay:.2f},{az:.2f})")
        self._svc.set_thrust(self._path, (ax, ay, az))
        if self.on_thrust_changed:
            self.on_thrust_changed(ax,ay,az)