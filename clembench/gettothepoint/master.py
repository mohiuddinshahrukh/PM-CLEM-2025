from dataclasses import dataclass
import os
from typing import Dict, Tuple, List, Union
import logging
import numpy as np
import re
import string
from grammar_checker import GrammarChecker
my_grammar_checker = GrammarChecker(language='en-US', delay_seconds=2)


from clemcore.backends import Model
from clemcore.clemgame import (GameSpec, GameMaster, GameBenchmark, Player, DialogueGameMaster, GameScorer,
                               GameError, ParseError)
from clemcore.clemgame.master import ParseError, RuleViolationError

from clemcore.clemgame.metrics import METRIC_ABORTED, METRIC_SUCCESS, METRIC_LOSE, METRIC_REQUEST_COUNT, \
    METRIC_REQUEST_COUNT_VIOLATED, METRIC_REQUEST_COUNT_PARSED, BENCH_SCORE
from clemcore.utils import file_utils, string_utils
from player import Seeker, Helper

logger = logging.getLogger(__name__)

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

def count_without_stopwords(text):
        stop_words = {
        # Pronouns
        'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours',
        'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers',
        'herself', 'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves',
        
        # Interrogatives
        'what', 'which', 'who', 'whom', 'whose', 'where', 'when', 'why', 'how',
        
        # Demonstratives
        'this', 'that', 'these', 'those',
        
        # Articles
        'a', 'an', 'the',
        
        # Conjunctions
        'and', 'but', 'or', 'nor', 'for', 'yet', 'so', 'because', 'since', 'as', 'if', 'unless',
        'while', 'until', 'although', 'though', 'whereas', 'whether',
        
        # Prepositions
        'of', 'at', 'by', 'for', 'with', 'through', 'during', 'before', 'after', 'above', 
        'below', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'into', 'onto',
        'upon', 'about', 'against', 'across', 'around', 'behind', 'beneath', 'beside',
        'between', 'beyond', 'inside', 'outside', 'toward', 'towards', 'within', 'without',
        'near', 'far', 'from', 'to', 'till', 'via',
        
        # Auxiliary verbs
        'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 
        'having', 'do', 'does', 'did', 'doing', 'will', 'would', 'shall', 'should', 
        'may', 'might', 'must', 'can', 'could', 'ought',
        
        # Common adverbs
        'not', 'no', 'yes', 'just', 'now', 'then', 'here', 'there', 'again', 'also',
        'still', 'only', 'very', 'too', 'quite', 'rather', 'much', 'more', 'most',
        'less', 'least', 'well', 'better', 'best', 'far', 'further', 'furthermore',
        'however', 'therefore', 'thus', 'hence', 'moreover', 'nevertheless', 'otherwise',
        
        # Others
        'some', 'any', 'all', 'both', 'each', 'every', 'either', 'neither', 'one', 'two',
        'few', 'many', 'several', 'enough', 'such', 'same', 'other', 'another', 'own',
        'like', 'than', 'so', 'too',

        # Pronouns (Pronomen)
        'ich', 'mir', 'mich', 'mein', 'meine', 'meiner', 'meines', 'meinem', 'meinen',
        'wir', 'uns', 'unser', 'unsere', 'unserer', 'unseres', 'unserem', 'unseren',
        'du', 'dir', 'dich', 'dein', 'deine', 'deiner', 'deines', 'deinem', 'deinen',
        'ihr', 'euch', 'euer', 'eure', 'eurer', 'eures', 'eurem', 'euren',
        'er', 'ihn', 'ihm', 'sein', 'seine', 'seiner', 'seines', 'seinem', 'seinen',
        'sie', 'ihr', 'ihre', 'ihrer', 'ihres', 'ihrem', 'ihren',
        'es', 'sich', 'sich', 'man',
        
        # Interrogatives (Fragewörter)
        'was', 'welche', 'welcher', 'welches', 'wer', 'wem', 'wen', 'wessen', 
        'wo', 'wohin', 'woher', 'wann', 'warum', 'weshalb', 'wieso', 'wie',
        
        # Demonstratives (Demonstrativpronomen)
        'dieser', 'diese', 'dieses', 'diesem', 'diesen', 'jener', 'jene', 'jenes', 'jenem', 'jenen',
        'das', 'dies', 'jenes',
        
        # Articles (Artikel)
        'der', 'die', 'das', 'den', 'dem', 'des',
        'ein', 'eine', 'einer', 'eines', 'einem', 'einen',
        
        # Conjunctions (Konjunktionen)
        'und', 'aber', 'oder', 'noch', 'denn', 'sondern', 'also', 'weil', 'da', 'seit', 'seitdem',
        'als', 'wenn', 'falls', 'es sei denn', 'während', 'bis', 'obwohl', 'obgleich',
        'wohingegen', 'ob', 'dass', 'damit',
        
        # Prepositions (Präpositionen)
        'von', 'zu', 'bei', 'mit', 'durch', 'während', 'vor', 'nach', 'über', 'unter',
        'auf', 'ab', 'an', 'in', 'aus', 'neben', 'zwischen', 'hinter', 'vor',
        'gegen', 'um', 'für', 'ohne', 'statt', 'anstatt', 'trotz', 'wegen', 'innerhalb',
        'außerhalb', 'oberhalb', 'unterhalb', 'nahe', 'fern', 'bis', 'entlang',
        
        # Auxiliary verbs (Hilfsverben)
        'bin', 'bist', 'ist', 'sind', 'seid', 'war', 'warst', 'waren', 'wart',
        'sein', 'gewesen', 'seiend', 'habe', 'hast', 'hat', 'haben', 'habt', 'hatte',
        'hattest', 'hatten', 'hattet', 'habend', 'gehabt', 'tue', 'tust', 'tut', 'tun',
        'tat', 'taten', 'getan', 'werde', 'wirst', 'wird', 'werden', 'werdet', 'wurde',
        'wurden', 'geworden', 'würde', 'würdest', 'würden', 'würdet', 'soll', 'sollst',
        'sollt', 'sollen', 'sollte', 'sollten', 'kann', 'kannst', 'könnt', 'können',
        'konnte', 'konnten', 'gekonnt', 'könnte', 'könnten', 'mag', 'magst', 'mögt',
        'mögen', 'mochte', 'mochten', 'gemocht', 'möchte', 'möchten', 'muss', 'musst',
        'müsst', 'müssen', 'musste', 'mussten', 'gemusst', 'müsste', 'müssten',
        'darf', 'darfst', 'dürft', 'dürfen', 'durfte', 'durften', 'gedurft', 'dürfte', 'dürften',
        
        # Common adverbs (Häufige Adverbien)
        'nicht', 'nein', 'ja', 'nur', 'nun', 'jetzt', 'dann', 'hier', 'da', 'dort',
        'wieder', 'auch', 'noch', 'schon', 'bereits', 'immer', 'nie', 'niemals',
        'sehr', 'zu', 'ziemlich', 'eher', 'viel', 'mehr', 'meist', 'am meisten',
        'wenig', 'weniger', 'am wenigsten', 'gut', 'besser', 'am besten', 'weit',
        'weiter', 'außerdem', 'jedoch', 'trotzdem', 'deshalb', 'deswegen', 'daher',
        'somit', 'dennoch', 'andernfalls', 'sonst',
        
        # Others (Andere)
        'einige', 'alle', 'beide', 'jede', 'jeder', 'jedes', 'entweder', 'weder',
        'eins', 'zwei', 'wenige', 'viele', 'mehrere', 'genug', 'solch', 'solche',
        'solcher', 'solches', 'selbst', 'selbe', 'selben', 'selber', 'andere', 'anderer',
        'anderes', 'anderen', 'eigen', 'eigene', 'eigener', 'eigenes', 'eigenen'
        }
        
        words = [word.lower().strip() for word in text.split() if word.strip()]
        content_words = [word for word in words if word not in stop_words]
        return len(content_words)

@dataclass
class GameState:
    target_word: str
    max_turns: int
    initial_prompt_seeker: str
    initial_prompt_helper: str
    current_sentence: str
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
        self.max_turns = self.experiment['max_turns']
        self.initial_prompt_seeker = self.experiment['initial_prompt_seeker']
        self.initial_prompt_helper = self.experiment['initial_prompt_helper']
        self.initial_prompt_helper = self.initial_prompt_helper.replace('@[TARGET_WORD]@', self.target_word)
        
        #uday updates
        self.current_sentence = ""

        self.helper_player = Helper(self.player_models[0])
        self.seeker_player = Seeker(self.player_models[1])

        self.add_player(self.helper_player, initial_prompt=self.initial_prompt_helper,
                        initial_context=self.current_sentence)

        self.add_player(self.seeker_player, initial_prompt=self.initial_prompt_seeker,
                        initial_context=self.current_sentence)

        self.state = GameState(game_instance["target_word"], initial_prompt_seeker=self.initial_prompt_seeker,
                               initial_prompt_helper=self.initial_prompt_helper, max_turns=self.max_turns,current_sentence=self.current_sentence)

    def _does_game_proceed(self):
        return not (self.state.aborted or self.state.failure or self.state.success)

    def _parse_response(self, player: Player, response: str) -> str:
        # Here we need to implement the grammar stuff and all and see if the response is correct or not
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
            if count_without_stopwords(parsed_response) > 3:
                self.state.aborted = True
                raise RuleViolationError("clue has more than three words", parsed_response)
        
            # Check if helper revealed the secret word
            if contains_secret_word(parsed_response, self.state.target_word):
                self.state.aborted = True
                raise RuleViolationError("helper revealed the secret word", parsed_response)
        
            self.log_to_self("valid sentence_fragment", parsed_response)
            self.current_sentence += f' {parsed_response}'
            # PARSED CURRENT SENTENCE
            print(f'\nPARSED CURRENT SENTENCE HELPER: {self.current_sentence}')
            self.set_context_for(self.seeker_player, self.current_sentence)

        if player == self.seeker_player:
            if len(parsed_response.split(" ")) > 1:
                self.state.aborted = True
                raise RuleViolationError("guess has more than one word", parsed_response)
            self.log_to_self("valid guess", parsed_response)

            print('self.seeker_player_RESPONSE:::::::', parsed_response)
            self.state.last_seeker_guess = parsed_response

            if self.state.last_seeker_guess.lower() == self.state.target_word.lower():
                #errors = my_grammar_checker.check_sentence_grammar(self.current_sentence)
                
                self.log_to_self("correct guess", "end game")
                self.state.success = True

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

