import logging
import random
from abc import ABC
import json

from clemcore.clemgame import Player
from clemcore.backends import Model
from typing import List, Dict
from clembench.gettothepoint.utils.file_loader import load_json_file
from clembench.gettothepoint.public.config_file_path import file_path

logger = logging.getLogger(__name__)


class Seeker(Player):
    def __init__(self, model: Model, name: str):
        super().__init__(model, name)

        self.configurations = load_json_file(file_path)

    def _custom_response(self, context: Dict) -> str:
        print("CODE CAME HERE SEEKER: ", context)
        return f'{self.configurations["SEEKER_PROMPT_WORD"]}criminals'


class Helper(Player):
    def __init__(self, model: Model, name: str):
        super().__init__(model, name)
        self.configurations = load_json_file(file_path)

    def _custom_response(self, context: Dict) -> str:
        print("CODE CAME HERE HELPER: ", context)
        return f'{self.configurations["HELPER_PROMPT_WORD"]}police loves catching'
