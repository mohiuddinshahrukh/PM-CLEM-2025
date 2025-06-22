import os
import random
import logging
from clemcore.clemgame import GameInstanceGenerator

logger = logging.getLogger(__name__)

MAX_TURNS = 7
LANGUAGE = "en"

# random.seed(73128361)

class GetToThePointGameInstanceGenerator(GameInstanceGenerator):
    def __init__(self):
        super().__init__(os.path.dirname(__file__))
        self.language = LANGUAGE
    
    def on_generate(self):
        # Load all word lists
        low_words = self.load_file(f'resources/low_level_words_{self.language}.txt').strip('\n').split('\n')
        medium_words = self.load_file(f'resources/medium_level_words_{self.language}.txt').strip('\n').split('\n')
        high_words = self.load_file(f'resources/high_level_words_{self.language}.txt').strip('\n').split('\n')
        
        # Load prompts
        prompt_seeker = self.load_file('resources/initial_prompts/initial_prompt_seeker.txt')
        prompt_helper = self.load_file('resources/initial_prompts/initial_prompt_helper.txt')
        
        # Create word pairs (starting_word, target_word) - 10 total instances
        # Distribution: 4 from low, 3 from medium, 3 from high
        word_pairs = []
        
        # Randomly select 8 words from low level (4 pairs)
        if len(low_words) >= 2:
            selected_low = random.sample(low_words, 2)
            low_pairs = [(selected_low[i], selected_low[i+1]) for i in range(0, 2, 2)]#2,_
            word_pairs.extend(low_pairs)
        
        # Randomly select 6 words from medium level (3 pairs)
        if len(medium_words) >= 2:
            selected_medium = random.sample(medium_words, 2)
            medium_pairs = [(selected_medium[i], selected_medium[i+1]) for i in range(0, 2, 2)]
            word_pairs.extend(medium_pairs)
        
        # Randomly select 6 words from high level (3 pairs)
        if len(high_words) >= 2:
            selected_high = random.sample(high_words, 2)
            high_pairs = [(selected_high[i], selected_high[i+1]) for i in range(0, 2, 2)]
            word_pairs.extend(high_pairs)
        
        # Create experiment with level specification
        experiment = self.add_experiment(f'exp_{self.language}')
        
        # Create game instances list
        game_instances = []
        
        for j, (starting_word, target_word) in enumerate(word_pairs):
            instance = {
                "game_id": j,
                "starting_word": starting_word.capitalize(),
                "target_word": target_word,
                "current_sentence_fragment": starting_word.capitalize()
            }
            game_instances.append(instance)
        
        # Set experiment structure according to your specification
        experiment['game_instances'] = game_instances
        experiment['max_turns'] = MAX_TURNS
        experiment['initial_prompt_seeker'] = prompt_seeker
        experiment['initial_prompt_helper'] = prompt_helper
        

if __name__ == '__main__':
    GetToThePointGameInstanceGenerator().generate()