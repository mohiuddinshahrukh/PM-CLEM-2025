from dataclasses import dataclass
from typing import Dict, Tuple, List, Union
import logging
import numpy as np
import re
import string
from grammar_checker import GrammarChecker

from clemcore.backends import Model
from clemcore.clemgame import (GameSpec, GameMaster, GameBenchmark, Player, DialogueGameMaster, GameScorer,
                               GameError, ParseError)
from clemcore.clemgame.master import ParseError, RuleViolationError

from clemcore.clemgame.metrics import METRIC_ABORTED, METRIC_SUCCESS, METRIC_LOSE, METRIC_REQUEST_COUNT, \
    METRIC_REQUEST_COUNT_VIOLATED, METRIC_REQUEST_COUNT_PARSED, BENCH_SCORE

from player import Seeker, Helper

logger = logging.getLogger(__name__)
grammar_checker = GrammarChecker(language='en-US', delay_seconds=2)

def contains_secret_word(response, target_word):
    if not response or not target_word:
        return False
        
    response_lower = response.lower()
    target_lower = target_word.lower()
    
    # Method 1: Exact word match (most restrictive)
    # Split response into words and check each word
    words = re.findall(r'\b\w+\b', response_lower)
    if target_lower in words:
        return True
    
    # Method 2: Check for target word as substring (more permissive)
    # This catches cases where target word might be part of another word
    if target_lower in response_lower:
        return True
    
    # Method 3: Check for variations with punctuation
    # Remove punctuation and check again
    translator = str.maketrans('', '', string.punctuation)
    clean_response = response_lower.translate(translator)
    clean_words = clean_response.split()
    if target_lower in clean_words:
        return True
    
    return False

import spacy

# Cache loaded spaCy models to avoid reloading
_spacy_models = {}

def count_without_stopwords(text: str, language: str = "en") -> int:
    # Map common language codes to spaCy models
    lang_model_map = {
        "en": "en_core_web_sm",
        "de": "de_core_news_sm",
        # Add more as needed
    }

    if language not in lang_model_map:
        raise ValueError(f"Unsupported language code: {language}")

    if language not in _spacy_models:
        _spacy_models[language] = spacy.load(lang_model_map[language])

    nlp = _spacy_models[language]
    doc = nlp(text)

    content_words = [token.text for token in doc if not token.is_stop and token.is_alpha]
    return len(content_words)

@dataclass
class GameState:
    target_word: str
    max_turns: int
    initial_prompt_seeker: str
    initial_prompt_helper: str
    success: bool = False
    failure: bool = False
    aborted: bool = False

    last_seeker_guess: str = None
    last_sentence_fragment: str = None
    last_sentence_fragment_error: str = None


class GetToThePoint(DialogueGameMaster):

    def __init__(self, game_name: str, game_path: str, experiment: Dict, player_models: List[Model]):
        super().__init__(game_name, game_path, experiment, player_models)

    def _on_setup(self, **game_instance):

        self.game_instance = game_instance
        self.target_word = game_instance['target_word']
        self.starting_word = game_instance['starting_word']
        self.initial_prompt_seeker = self.experiment['initial_prompt_seeker']
        self.initial_prompt_helper = self.experiment['initial_prompt_helper']
        self.max_turns = self.experiment['max_turns']
        self.initial_prompt_helper = self.initial_prompt_helper.replace('@[TARGET_WORD]@', self.target_word).replace('@[STARTING_WORD]@', self.starting_word)
        self.current_sentence = game_instance['current_sentence_fragment']

        self.helper_player = Helper(self.player_models[0])
        self.seeker_player = Seeker(self.player_models[1])

        self.add_player(self.helper_player, initial_prompt=self.initial_prompt_helper,initial_context="")

        self.add_player(self.seeker_player, initial_prompt=self.initial_prompt_seeker,initial_context="")

        self.state = GameState(game_instance["target_word"], initial_prompt_seeker=self.initial_prompt_seeker,
                               initial_prompt_helper=self.initial_prompt_helper,
                               max_turns=self.max_turns)

    def _does_game_proceed(self):
        return not (self.state.aborted or self.state.failure or self.state.success)

    def _parse_response(self, player: Player, response: str) -> str:
        if response:
            lines = response.split('\n')
            response = lines[0].replace('CLUE:', '').replace("GUESS:", "").strip()
            thought = lines[1].replace('COT:', '').strip()
            cleaned_response = response.lower()
            print(f"\n\n\n[ParsedResponse] Player '{player.name}' responded: {cleaned_response}")
            print(f"\n\n\n[COT] Player '{player.name}' responded: {thought}")
            return cleaned_response
        else:
            print(f"[ParsedResponse] Player '{player.name}' gave no response.")
            raise ParseError

    def _advance_game(self, player: Player, parsed_response: str):

        if player == self.helper_player:
            # Check if response is too long
            if not 1 <= count_without_stopwords(parsed_response) <= 6:
                raise RuleViolationError("clue has more words", parsed_response)
        
            # Check if helper revealed the secret word
            if contains_secret_word(parsed_response, self.state.target_word):
                raise RuleViolationError("helper revealed the secret word", parsed_response)
            
            self.log_to_self("valid sentence_fragment", parsed_response)
            self.current_sentence += f' {parsed_response}'
            # PARSED CURRENT SENTENCE
            print(f'\nPARSED CURRENT SENTENCE HELPER: {self.current_sentence}')
            self.set_context_for(self.seeker_player, self.current_sentence)

        if player == self.seeker_player:
            if len(parsed_response.split(" ")) > 1:
                raise RuleViolationError("guess has more words", parsed_response)
            self.log_to_self("valid guess", parsed_response)

            print('self.seeker_player_RESPONSE:::::::', parsed_response)
            self.state.last_seeker_guess = parsed_response

            if parsed_response.lower() == self.state.target_word.lower():
                print(f"\n-- Sentence for grammar: {self.current_sentence}")
                errors= grammar_checker.check_sentence_grammar(self.current_sentence)
                if not errors:
                    self.log_to_self("correct guess", "end game")
                    self.state.success = True
                for error in errors:
                    print(f"\n-- Error {error}")
                raise RuleViolationError("Ungrammatical sentence", parsed_response)
                
            self.current_sentence += f' {parsed_response}'
            self.set_context_for(self.helper_player, self.current_sentence)

        if self.current_round == self.state.max_turns - 1:  # zero-based
            raise RuleViolationError(f"max rounds ({self.state.max_turns}) reached")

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
