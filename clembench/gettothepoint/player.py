import logging
import random
from abc import ABC

from clemcore.clemgame import Player
from clemcore.backends import Model
from typing import List, Dict

logger = logging.getLogger(__name__)


class Seeker(Player):
    def __init__(self, model: Model, name: str):
        super().__init__(model, name)
        self._custom_response = []

    def _custom_response(self, context: Dict) -> str:
        pass


class Helper(Player):
    def _custom_response(self, context: Dict) -> str:
        pass

    def __init__(self, model: Model, name: str):
        super().__init__(model, name)
        self._custom_response = []
