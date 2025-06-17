import os
import random
import logging
from clemcore.clemgame import GameInstanceGenerator

logger = logging.getLogger(__name__)

MAX_TURNS = 7
LANGUAGE = "en"

# Seed for reproducibility
#random.seed(73128361)

class GetToThePointGameInstanceGenerator(GameInstanceGenerator):
    def __init__(self):
        super().__init__(os.path.dirname(__file__))
        self.language = LANGUAGE
    
    def on_generate(self):
        # Load all word lists
        low_words = self.load_file('resources/low_level_words.txt').strip('\n').split('\n')
        medium_words = self.load_file('resources/medium_level_words.txt').strip('\n').split('\n')
        high_words = self.load_file('resources/high_level_words.txt').strip('\n').split('\n')
        
        # Load prompts
        prompt_seeker = self.load_file('resources/initial_prompts/initial_prompt_seeker.txt')
        prompt_helper = self.load_file('resources/initial_prompts/initial_prompt_helper.txt')
        
        # Randomly select words from each difficulty level
        selected_low = random.sample(low_words, 0)
        selected_medium = random.sample(medium_words, 3)
        selected_high = random.sample(high_words, 0)
        
        # Combine all selected words
        target_words = selected_low + selected_medium + selected_high
        
        # Create experiment with the specified structure
        experiment = self.add_experiment(f'exp_{self.language}')
        
        # Create game instances list
        game_instances = []
        for j, word in enumerate(target_words):
            instance = {
                "game_id": j,
                "target_word": word
            }
            game_instances.append(instance)
        
        # Set experiment structure according to your specification
        experiment['game_instances'] = game_instances
        experiment['max_turns'] = MAX_TURNS 
        experiment['initial_prompt_seeker'] = prompt_seeker
        experiment['initial_prompt_helper'] = prompt_helper
        

if __name__ == '__main__':
    GetToThePointGameInstanceGenerator().generate()