import os
import random
import logging
from clemcore.clemgame import GameInstanceGenerator

logger = logging.getLogger(__name__)


class GetToThePointGameInstanceGenerator(GameInstanceGenerator):
    def __init__(self):
        super().__init__(os.path.dirname(__file__))
        self.configurations = self.load_json('./resources/config.json')
        self.game_name = self.configurations['game_name']
        self.language = self.configurations['language']

    def on_generate(self):
        start_and_target_words = self.load_json('resources/get_to_the_point_words.json')
        start_words = self.load_file('resources/start_words.txt').strip('\n').split('\n')
        target_words = self.load_file('resources/target_words.txt').strip('\n').split('\n')
        prompt_seeker = self.load_file('resources/initial_prompts/initial_prompt_seeker.txt')
        prompt_helper = self.load_file('resources/initial_prompts/initial_prompt_helper.txt')

        for level in range(self.configurations['n_experiments']):
            experiment = self.add_experiment(f'exp_level_{str(level + 1)}_{self.language}')
            experiment['initial_prompt_seeker'] = prompt_seeker
            experiment['initial_prompt_helper'] = prompt_helper
            experiment['maximum_seeker_guesses'] = self.configurations['n_guesses']

            for j_index in range(self.configurations['n_instances']):
                instance = self.add_game_instance(experiment, j_index)
                start_word = random.choice(start_and_target_words[f'level_{level + 1}'])
                start_and_target_words[f'level_{level + 1}'].remove(start_word)

                target_word = random.choice(start_and_target_words[f'level_{level + 1}'])
                start_and_target_words[f'level_{level + 1}'].remove(target_word)

                instance['starting_word'] = start_word
                instance['target_word'] = target_word
                instance['current_sentence_fragment'] = start_word


if __name__ == '__main__':
    GetToThePointGameInstanceGenerator().generate()
