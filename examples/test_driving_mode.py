import os
import pytest
from ecutest.lifecycle import EcuTestController
from ecutest.toolaccess import ToolAccess, Map

@pytest.fixture(scope="module", autouse=True)
def setup_ecutest():
    """
    starts and stops ecu.test for the test module via the lifecycle api.
    """
    workspaceRoot = os.path.join(os.path.dirname(__file__), "ecu.test-code")
    ctrl = EcuTestController()
    ctrl.start(workspace=workspaceRoot,
               tbc=os.path.join(workspaceRoot, 'Configurations', 'Testlab_HiL_M.tbc'),
               tcf=os.path.join(workspaceRoot, 'Configurations', 'SW_Ver_1.tcf')
               )
    yield
    ctrl.stop()

def test_driving_mode():
    """ Integration test to check driving mode.
    It's using bus, model and measurement interfaces based on arxml, a2l and model description.
    """
    ta = ToolAccess()

    # init test environment
    with ta.init():
        # declare/ register variables
        terminal = ta.model_var("Plant model/Model Root/TERMS/Term30 [0|1]/Value")
        engine_params = ta.calib_var('Engine-Control/KFZW_GKF')
        battery_soc = ta.meas_var("Battery-Control/SoC")
        bus_driving_mode = ta.bus_signal("EPT-CAN/ELECTRIC_POWER_TRAIN/CONTROL_SIGNALS_BUS/CONTROL_SIGNALS_BUS/DRIVING_MODE")
        model_driving_mode = ta.model_var("Plant model/Model Root/CTRL_VEH/DriveMode [0|1|2|3|4]/Value")
        inca_check_connection = ta.job("INCA/CheckAllConnections")
        bus_send_frame = ta.job("BUS01/SendFrame")
        bus_read_frame = ta.job("BUS01/ReadFrame")

        rec = ta.recording("C:\\temp\\recording", [terminal, model_driving_mode])

        # start execution
        with ta.run():
            rec.start()
            # precondition
            print(inca_check_connection())
            terminal.write(1)
            print(f"SoC: {battery_soc.read()}")
            assert battery_soc.read() >= 70

            # action
            model_driving_mode.write(1)
            assert bus_driving_mode.read() == model_driving_mode.read() == 1
            rec.stop()

            # using jobs with binary data
            frameId = 0x1f4
            frameData = b'\x12\x34\x56\x78\xab\xcd\xef\x12'
            bus_send_frame(frameId, frameData)
            assert(bus_read_frame(frameId) == frameData)

            # working with complex data types (Vector, Curve, Matrix, Map)
            m = Map(x_axis=[0, 10], y_axis=[11, 22, 33], values=[[0.1, 0.2, 0.3], [1.5, 2.5, 3.5]])
            engine_params.write(m)
            m2 = engine_params.read()
            assert m2.shape == (2, 3)
            assert m2.values[0][0] == 0.1
            assert m2.x_axis[0] == 0
            assert m2.y_axis[0] == 11
            assert m2 == m  # equality check of the whole map checks values and both axes

            # create a second recording
            rec.start()
            ta.simu_wait(1)
            rec.stop()
        recordingInfos = rec.finish()
    for recIdx, recording in enumerate(recordingInfos):
        print(f"Recording #{recIdx} is in { recording['type']} format")
        for fileIdx, recordedFile in enumerate(recording['files']):
            print(f"    File #{fileIdx} is at {recordedFile}")
            # TODO: inspect or archive the file
            os.unlink(recordedFile)


if __name__ == "__main__":
    pytest.main()
