from ovos_utils import classproperty
from ovos_workshop.skills import OVOSSkill
from ovos_workshop.decorators import intent_handler
from ovos_utils.process_utils import RuntimeRequirements


class LumiIdentitySkill(OVOSSkill):

    @classproperty
    def runtime_requirements(cls):
        return RuntimeRequirements(
            internet_before_load=False,
            network_before_load=False,
            gui_before_load=False,
            requires_internet=False,
            requires_network=False,
            requires_gui=False,
            no_internet_fallback=True,
            no_network_fallback=True,
            no_gui_fallback=True
        )

    def initialize(self):
        self.log.info("LUMI Identity Skill initialized")

    @intent_handler("identity.intent")
    def handle_identity(self, message):
        self.log.info("LUMI Identity intent matched")
        self.speak_dialog("identity")
