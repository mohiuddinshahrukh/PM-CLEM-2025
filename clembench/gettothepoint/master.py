from dataclasses import dataclass
from typing import Dict, List
import logging
import numpy as np

from clemcore.backends import Model, CustomResponseModel, ModelSpec
from clemcore.clemgame import (GameSpec, GameMaster, GameBenchmark, Player, DialogueGameMaster, GameScorer,
                               GameError, ParseError)
from clemcore.clemgame.master import RuleViolationError

from clemcore.clemgame.metrics import METRIC_ABORTED, METRIC_SUCCESS, METRIC_LOSE, METRIC_REQUEST_COUNT, \
    METRIC_REQUEST_COUNT_VIOLATED, METRIC_REQUEST_COUNT_PARSED, BENCH_SCORE

from player import Seeker, Helper
from clemcore.utils import file_utils

logger = logging.getLogger(__name__)


@dataclass
class GameState:
    start_word: str
    target_word: str

    maximum_seeker_guesses: int
    initial_prompt_seeker: str
    initial_prompt_helper: str
    range_of_word_additions: int
    current_sentence_fragment: str
    last_seeker_guess: str

    success: bool = False
    failure: bool = False
    aborted: bool = False


class GetToThePoint(DialogueGameMaster):

    def __init__(self, game_name: str, game_path: str, experiment: Dict, player_models: List[Model]):
        super().__init__(game_name, game_path, experiment, player_models)
        self.configurations = self.load_json('./resources/config.json')
        # self.game_instance =

    def _on_setup(self, **game_instance):

        self.game_instance = game_instance
        self.target_word = game_instance['target_word']
        self.start_word = game_instance['start_word']
        self.initial_prompt_seeker = self.experiment['initial_prompt_seeker']
        self.initial_prompt_helper = self.experiment['initial_prompt_helper']
        self.maximum_seeker_guesses = self.experiment['maximum_seeker_guesses']

        # REGEX
        self.range_of_word_additions = self.configurations['game_regex']['range_of_word_additions']
        self.clue_word_regex: str = self.configurations['game_regex']['HELPER_PROMPT_WORD'].lower()
        self.guess_word_regex: str = self.configurations['game_regex']['SEEKER_PROMPT_WORD'].lower()

        # Replacement of variables in prompts
        self.initial_prompt_helper = self.initial_prompt_helper.replace('$START_WORD$', self.start_word).replace(
            '$TARGET_WORD$', self.target_word).replace('$N$', str(self.maximum_seeker_guesses)).replace(
            '$HELPER_PROMPT_WORD$', self.configurations['game_regex']['HELPER_PROMPT_WORD'])

        self.initial_prompt_seeker = self.initial_prompt_seeker.replace('$N$',
                                                                        str(self.maximum_seeker_guesses)).replace(
            '$SEEKER_PROMPT_WORD$', self.configurations['game_regex']['SEEKER_PROMPT_WORD'])

        self.current_sentence_fragment = game_instance['current_sentence_fragment']

        # MODEL assignment
        self.helper_player = Helper(self.player_models[0], 'Helper')
        self.seeker_player = Seeker(self.player_models[1], 'Seeker')

        self.add_player(self.helper_player, initial_prompt=self.initial_prompt_helper,
                        initial_context=self.current_sentence_fragment)

        self.add_player(self.seeker_player, initial_prompt=self.initial_prompt_seeker)

        # GAME_STATE setup
        self.state = GameState(start_word=self.start_word, target_word=self.target_word,
                               initial_prompt_seeker=self.initial_prompt_seeker,
                               initial_prompt_helper=self.initial_prompt_helper,
                               maximum_seeker_guesses=self.maximum_seeker_guesses,
                               range_of_word_additions=self.range_of_word_additions,
                               current_sentence_fragment=self.current_sentence_fragment, last_seeker_guess='')

    def _ensure_correct_prefix(self, player: Player, response: str):
        if player == self.helper_player and not response.startswith(self.clue_word_regex):
            self.log_to_self(f"Helper clue is missing the tag: {self.clue_word_regex}", "abort game")
            raise ParseError(f"Helper clue is missing the tag: {self.clue_word_regex}")

        if player == self.seeker_player and not response.startswith(self.guess_word_regex):
            self.log_to_self(f"Seeker guess is missing the tag: {self.guess_word_regex}", "abort game")
            raise ParseError(f"Seeker guess is missing the tag: {self.guess_word_regex}")

    def _validate_word_count(self, player: Player, response: str):
        tokens = response.strip().split()

        # Remove the prefix (CLUE: or GUESS:)
        content_tokens = tokens[1:]

        if player == self.helper_player:
            length_of_words_added_by_helper = len(content_tokens) - 1
            if length_of_words_added_by_helper > self.range_of_word_additions:
                msg = (
                    f"Helper added {length_of_words_added_by_helper} words. "
                    f"Allowed: {self.range_of_word_additions}"
                )
                self.log_to_self(msg, "abort game")
                raise GameError(msg)

        if player == self.seeker_player:
            if len(content_tokens) != 1:
                msg = "Seeker guess must be exactly one word"
                self.log_to_self(msg, "abort game")
                raise GameError(msg)

    def _parse_response(self, player: Player, response: str) -> str:
        response = response.strip().lower()

        # Human players don't need to write the prefix themselves
        if player.model.get_name() == 'human':
            prefix = self.guess_word_regex if player == self.seeker_player else self.clue_word_regex
            response = f'{prefix} {response}'

        # Check the prefix validity
        self._ensure_correct_prefix(player, response)

        # Enforce word-count constraints
        self._validate_word_count(player, response)

        return response

    def _handle_helper_response(self, response: str):
        # Check for target word reveal
        if self.target_word.lower() in response.lower():
            msg = "Target word revealed in sentence fragment"
            self.log_to_self(f"invalid format: {msg}", "abort game")
            raise RuleViolationError(msg)

        # Save the clue fragment (with leading space for context)
        self.current_sentence_fragment = f" {response}"
        self.set_context_for(self.seeker_player, self.current_sentence_fragment)

    def _handle_seeker_response(self, response: str):
        self.state.last_seeker_guess = response

        if self.state.target_word.lower() in response.lower():
            self.log_to_self("correct guess", "end game")
            self.state.success = True
        else:
            self.set_context_for(self.helper_player, self.state.last_seeker_guess)

    def _advance_game(self, player: Player, parsed_response: str):
        if self.current_round >= self.state.maximum_seeker_guesses:
            raise RuleViolationError(
                f"Maximum rounds ({self.state.maximum_seeker_guesses}) reached"
            )

        if player == self.helper_player:
            self._handle_helper_response(parsed_response)

        elif player == self.seeker_player:
            self._handle_seeker_response(parsed_response)

    def _does_game_proceed(self):
        return not (self.state.aborted or self.state.failure or self.state.success)

    def _on_game_error(self, error: GameError):
        # note: we could also introduce more concrete subclasses e.g. InvalidClueError and handle them here individually
        self.log_to_self(error.reason, "failed game")
        self.state.clue_error = error.reason
        self.state.failure = True

    def compute_turn_score(self):
        return 1 if self.state.success else 0

    def _on_parse_error(self, error: ParseError):
        self.log_to_self("invalid format", "abort game")
        self.state.aborted = True

    def compute_episode_score(self):
        if self.state.success:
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


def main():
    pass


# select one experiment and instance
# Need to make changes here, master shouldn't have access to instances.json file.

# experiment_1 = experiments["experiments"][0]
# game_1 = experiment_1["game_instances"][0]
# helper_model = CustomResponseModel(ModelSpec.from_name("mock"))
# seeker_model = CustomResponseModel(ModelSpec.from_name("programmatic"))
# master = GetToThePoint("get_to_the_point", game_path, experiment_1, [helper_model, seeker_model])
# master.setup(**game_1)
# master.play()


if __name__ == '__main__':
    main()
