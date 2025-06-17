import os.path
from typing import Dict, Tuple, List, Union
import logging

import numpy as np

from clemcore.backends import Model
from clemcore.clemgame import (GameSpec, GameMaster, GameBenchmark, Player, DialogueGameMaster, GameScorer,
                               GameError, ParseError)
from clemcore.clemgame.master import ParseError, RuleViolationError

from clemcore.clemgame.metrics import METRIC_ABORTED, METRIC_SUCCESS, METRIC_LOSE, METRIC_REQUEST_COUNT, \
    METRIC_REQUEST_COUNT_VIOLATED, METRIC_REQUEST_COUNT_PARSED, BENCH_SCORE
from clemcore.utils import file_utils, string_utils


logger = logging.getLogger(__name__)


class Seeker(Player):

    def __init__(self, model: Model):
        super().__init__(model)
        self._custom_responses = ["Apple", "Banana", "Cherry"]

    def _custom_response(self, messages):
        word = self._custom_responses.pop(0)
        return f'GUESS: {word}'


class Helper(Player):

    def __init__(self, model: Model):
        super().__init__(model)
        self._custom_responses = ["My first help is ...", "My second help is ...", "My third help is ..."]

    def _custom_response(self, messages):
        clue = self._custom_responses.pop(0)
        return f"CLUE: {clue}"
    
class GetToThePoint(DialogueGameMaster):

    def __init__(self, game_name: str, game_path: str, experiment: Dict, player_models: List[Model]):
        super().__init__(game_name, game_path, experiment, player_models)
        self.max_rounds: int = experiment["max_turns"]

 
    def _on_setup(self, **game_instance):

        self.game_instance = game_instance
        self.target_word = game_instance['target_word']
        self.max_turns = game_instance['max_turns']
        self.initial_prompt_seeker = self.experiment['initial_prompt_seeker']
        self.initial_prompt_helper = self.experiment['initial_prompt_helper']
        self.initial_prompt_helper = self.initial_prompt_helper.replace('@[TARGET_WORD]@', self.target_word)
        
        #uday updates
        self.current_sentence = ""

        self.describer = Helper(self.player_models[0])
        self.guesser = Seeker(self.player_models[1])

        self.add_player(self.describer, initial_prompt=self.initial_prompt_helper)

        self.add_player(self.guesser, initial_prompt=self.initial_prompt_seeker)


        self.invalid_response = False
        self.clue_error = None
        self.guess_word = None

    def _does_game_proceed(self):
        #return not (self.state.aborted or self.state.failure or self.state.success)
        if self.is_terminal():
            if self.is_aborted():
                self.log_to_self("invalid format", "abort game")
            if self.is_clue_error():  # stop game if clue is wrong (for now)
                self.log_to_self("invalid clue", self.clue_error["message"])
            if self.is_turn_limit_reached():
                self.log_to_self("max rounds reached", str(self.max_rounds))
            if self.is_success():
                self.log_to_self("correct guess", "end game")
            return False
        return True

    def is_terminal(self):
        if self.is_aborted():
            return True
        if self.is_failure():
            return True
        if self.is_success():
            return True
        return False

    def is_aborted(self):
        return self.invalid_response

    def is_failure(self):
        if self.is_clue_error():
            return True
        if self.is_turn_limit_reached():
            return True
        return False

    def is_clue_error(self):
        return self.clue_error is not None

    def is_turn_limit_reached(self):
        return self.current_round >= self.max_rounds

    def is_success(self):
        return self.guess_word == self.target_word

    def _validate_player_response(self, player: Player, utterance: str) -> bool:
        if player == self.guesser:
            # validate response format
            if not utterance.startswith("GUESS:"):
                self.invalid_response = True
                return False
            self.log_to_self("valid response", "continue")
            # extract guess word
            guess_word = utterance.replace("GUESS:", "")
            guess_word = guess_word.strip()
            guess_word = guess_word.lower()
            guess_word = string_utils.remove_punctuation(guess_word)
            print("******** GUESSER :",utterance)
            self.guess_word = guess_word.lower()
            self.log_to_self("valid guess", self.guess_word)
        if player == self.describer:
            # validate response format
            if not utterance.startswith("CLUE:"):
                self.invalid_response = True
                return False
            self.log_to_self("valid response", "continue")
            print("*+++++++* HELPER :",utterance)
            # validate clue
            #clue, errors = check_clue(utterance, self.target_word, self.related_words, return_clue=True)
            if False:#errors:
                error = errors[0]  # highlight single error
                self.clue_error = error
                return False
            #self.log_to_self("valid clue", clue)
        return True

    def _on_valid_player_response(self, player: Player, parsed_response: str):
        if player == self.describer:
            self.set_context_for(self.guesser, parsed_response)
        if player == self.guesser:
            self.set_context_for(self.describer, parsed_response)

    def compute_response_score(self, response, context):
        return 1 if self.is_success() else 0

    def compute_episode_score(self):
        if self.is_success():
            return 100 / (self.current_round + 1)  # zero-based
        return 0
    
    

    def _on_after_game(self):
        self.log_key(METRIC_ABORTED, int(self.state.aborted))
        self.log_key(METRIC_LOSE, int(self.state.failure))
        self.log_key(METRIC_SUCCESS, int(self.state.success))


class GetToThePointGameScorer(GameScorer):

    def __init__(self, game_name: str, experiment: Dict, game_instance: Dict):
        super().__init__(game_name, experiment, game_instance)

    def compute_round_score(self, round_idx, round_events: List[Dict]) -> None:
        seeker_won = False
        # print('\nRound index: ', round_idx)
        # print('\nRound events: ', round_events)
        # print('\n')

        for event in round_events:
            if event["action"]["type"] == "correct guess":
                seeker_won = True
            self.log_round_score(round_idx, 'Accuracy', 1 if seeker_won else 0)

    def compute_episode_scores(self, interactions: Dict):
        num_rounds = len(interactions["turns"])
        if interactions[METRIC_SUCCESS]:
            self.log_episode_score(BENCH_SCORE, 100 / num_rounds)
        elif interactions[METRIC_LOSE]:
            self.log_episode_score(BENCH_SCORE, 0)
        elif interactions[METRIC_ABORTED]:
            self.log_episode_score(BENCH_SCORE, np.nan)
        else:
            raise ValueError("Missing outcome value (success, failure, abort) in interactions.json")


class GetToThePointGameBenchmark(GameBenchmark):

    def __init__(self, game_spec: GameSpec):
        super().__init__(game_spec)

    def create_game_master(self, experiment: Dict, player_models: List[Model]) -> GameMaster:
        return GetToThePoint(self.game_name, self.game_path, experiment, player_models)

    def create_game_scorer(self, experiment: Dict, game_instance: Dict) -> GameScorer:
        return GetToThePointGameScorer(self.game_name, experiment, game_instance)

