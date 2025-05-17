import os.path
from typing import Dict, Tuple, List, Union
import logging
import numpy as np

from clemcore.backends import Model
from clemcore.clemgame import GameSpec, GameMaster, GameBenchmark, Player, DialogueGameMaster, GameScorer, GameRecorder
from clemcore.clemgame.metrics import METRIC_ABORTED, METRIC_SUCCESS, METRIC_LOSE, METRIC_REQUEST_COUNT, \
    METRIC_REQUEST_COUNT_VIOLATED, METRIC_REQUEST_COUNT_PARSED, METRIC_REQUEST_SUCCESS, BENCH_SCORE
from clemcore.utils import file_utils, string_utils



class getToThePoint(DialogueGameMaster):
    """
    This class implements a get to the point game in which player A (the guesser) is guessing a
    target word that player B (the helper) already knows. Player B cannot use the target
    word in their explanation.
    """
    
    def __init__(self, game_name: str, game_path: str, experiment: Dict, player_models: List[Model]):
        super().__init__(game_name, game_path, experiment, player_models)
        self.max_rounds: int = experiment["max_turns"]
    
    
    def _on_setup(self, **game_instance):
        self.game_instance = game_instance

        self.target_word = game_instance["target_word"]
        self.related_words = game_instance["related_word"]

        describer_initial_prompt = self.experiment["describer_initial_prompt"]
        describer_initial_prompt = describer_initial_prompt.replace("$TARGET_WORD$", self.target_word)
        rel_words = f"- {self.related_words[0]}\n- {self.related_words[1]}\n- {self.related_words[2]}"
        describer_initial_prompt = describer_initial_prompt.replace("$REL_WORD$", rel_words)
        describer_initial_prompt = describer_initial_prompt.replace("$N$", str(self.max_rounds))

        guesser_initial_prompt = self.experiment["guesser_initial_prompt"]
        guesser_initial_prompt = guesser_initial_prompt.replace("$N$", str(self.max_rounds))

        self.describer = WordDescriber(self.player_models[0])
        self.guesser = WordGuesser(self.player_models[1])

        self.add_player(self.describer, initial_context=describer_initial_prompt)
        self.add_player(self.guesser, initial_prompt=guesser_initial_prompt)

        self.invalid_response = False
        self.clue_error = None
        self.guess_word = None
    
    def _does_game_proceed(self):
        """Proceed as long as the word hasn't been guessed and the maximum length isn't reached.
        """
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
        # To be implemented
        pass
    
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

class TabooScorer(GameScorer):
    # To be implemented
    
    def __init__(self, game_name: str, experiment: Dict, game_instance: Dict):
        super().__init__(game_name, experiment, game_instance)

    def compute_scores(self, episode_interactions: Dict) -> None:
        # To be implemented
        pass
    pass

class GetToThePoint(GameBenchmark):

    def __init__(self, game_spec: GameSpec):
        super().__init__(game_spec)
        # TODO: experiment could also be set through GameSpec

    def create_game_master(self, experiment: Dict, player_models: List[Model]) -> GameMaster:
        pass
        # need to add get_to_the_point code here 
        # return Taboo(self.game_name, self.game_path, experiment, player_models)

    def create_game_scorer(self, experiment: Dict, game_instance: Dict) -> GameScorer:
        pass
        # need to add get_to_the_point code here 
        # return TabooScorer(self.game_name, experiment, game_instance)


def main():
    # select one experiment and instance
    game_path = os.path.dirname(os.path.abspath(__file__))
    experiments = file_utils.load_json("in/instances.json", game_path)
    experiment_1 = experiments["experiments"][0]
    game_1 = experiment_1["game_instances"][0]
    master = Taboo("taboo", experiment_1, ["mock", "mock"])
    master.setup(**game_1)
    master.play()


if __name__ == '__main__':
    main()
    