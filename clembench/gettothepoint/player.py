import logging
import random
from clemcore.clemgame import Player
from clemcore.backends import Model
from typing import List, Dict

logger = logging.getLogger(__name__)


class Seeker(Player):
    def __init__(self, model: Model, name: str = 'seeker'):
        super().__init__(model, name)

    def _custom_response(self, context: Dict) -> str:
        print("\n-----Code flow came here-----")
        print("-----This is SEEKER-----")

        return ''


class Helper(Player):
    def __init__(self, model: Model, name: str = 'helper'):
        super().__init__(model, name)

    def _custom_response(self, context: Dict) -> str:
        print("\n-----Code flow came here-----")
        print("-----This is HELPER-----")

        return ''
