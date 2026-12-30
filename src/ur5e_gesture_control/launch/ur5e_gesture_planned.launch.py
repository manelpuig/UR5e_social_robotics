from ur5e_gesture_control.gesture_launch import gesture_launch


def generate_launch_description():
    return gesture_launch('ur5e_gesture_planned', single_step=True)
