import os
import pytest
from ecutest.lifecycle import EcuTestController
from ecutest.toolaccess import ToolAccess

"""
    This example demonstrates the usage of constants in pytest and test.guide.
    Constants can be used to attach additional information to the test case and its report on test.guide.

    To demonstrate the usage of constants, we create a custom fibonacci function, 
    override its description and attach it as a constant to the test.
    The function is then used in the test to write to a calibration variable.

    To actually see the results in test.guide, follow the setup instructions in the documentation
"""


# starts and stops ecu.test for the test module via the lifecycle api.
@pytest.fixture(scope="module", autouse=True)
def setup_ecutest():
    workspaceRoot = os.path.join(os.path.dirname(__file__), "ecu.test-code")
    ctrl = EcuTestController()
    ctrl.start(workspace=workspaceRoot,
               tbc=os.path.join(workspaceRoot, 'Configurations', 'Testlab_HiL_M_Diag.tbc'),
               tcf=os.path.join(workspaceRoot, 'Configurations', 'SW_Ver_1.tcf')
               )
    yield
    ctrl.stop()


# Alternatively an already started instance of ecu.test can be used:
# def setup_ecutest():
#     """
#     Assumes that ecu.test is started, the webserver is running and the correct TBC/TCF are loaded.
#     """
#     ctrl = EcuTestController()
#     ctrl.start_webapi()
#     yield
#     ctrl.stop()


# Constants can be declared globally for the whole module.
# Be aware that pytestmark as variable name is obligatory
# See https://docs.pytest.org/en/stable/example/markers.html#marking-whole-classes-or-modules for more information
pytestmark = pytest.mark.constants(GLOBAL_CONSTANT="This is a global constant, available in all tests of this module")

# constants use the repr()-representation for printing and reporting in test.guide
# so for demonstration purposes we override this here
# (To override a function's repr, we need to create it as a class as the function type is immutable)
class fibonacci:
    def __call__(self, n):
        if n <= 0:
            return 0
        elif n == 1:
            return 1
        else:
            return self(n-1) + self(n-2)

    def __repr__(self):
        return f'Custom Description of the Fibonacci function'

# pytest.mark.constants allows to attach named constants to the test and test-guide report
# These must always be given as keyword arguments (`key = value`-Pairs)
# Multiple constants can either be declared at once or in multiple @pytest.mark.constants decorators
@pytest.mark.constants(ARCH="x86_64", OS="Windows", TEST_PURPOSE="This test is meant to demonstrate the usage of constants in pytest")
@pytest.mark.constants(REPETITIONS=10)
# Constants can also be complex types/objects, like dicts.
@pytest.mark.constants(MY_CUSTOM_FUNCTIONS={"fibonacci_repr": fibonacci()})
def test_constants_example(constants):
    ta = ToolAccess()

    # init test environment
    with ta.init():
        # declare/ register variables
        battery = ta.calib_var("Battery-Control/A0_KW")

        # start execution
        with ta.run():
            # Constants can be accessed as attributes via the constants fixture 
            for i in range(constants.REPETITIONS):
                battery.write(constants.MY_CUSTOM_FUNCTIONS["fibonacci_repr"](i))

                assert battery.read() == constants.MY_CUSTOM_FUNCTIONS["fibonacci_repr"](i)

# Some more examples demonstrating the scope of constants
@pytest.mark.constants(MODULE_CONSTANT = "This is a module constant, it is available in all sub-tests")
class TestConstantModule:
    @pytest.mark.constants(TEST_CASE_CONSTANT="This is a test case constant, it is only available in this test case")
    def test_constants_example_2(self, constants):
        assert constants.TEST_CASE_CONSTANT is not None
        assert constants.MODULE_CONSTANT is not None
        assert constants.GLOBAL_CONSTANT is not None

    def test_constants_example_3(self, constants):
        assert not hasattr(constants, "TEST_CASE_CONSTANT")

        assert constants.MODULE_CONSTANT is not None
        assert constants.GLOBAL_CONSTANT is not None



if __name__ == "__main__":
    pytest.main()
