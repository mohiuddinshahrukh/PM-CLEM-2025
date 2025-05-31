import os
import random
import logging

from clemcore.clemgame import GameInstanceGenerator

logger = logging.getLogger(__name__)

N_INSTANCES = 1
LANGUAGE = "en"
# Seed for reproducibility
random.seed(73128361)


class GetToThePointGameInstanceGenerator(GameInstanceGenerator):
    def __init__(self):
        super().__init__(os.path.dirname(__file__))
        self.language = LANGUAGE

    def on_generate(self):
        start_words = self.load_file('resources/start_words.txt').strip('\n').split('\n')
        target_words = self.load_file('resources/target_words.txt').strip('\n').split('\n')
        prompt_seeker = self.load_file('resources/initial_prompts/initial_prompt_seeker.txt')
        prompt_helper = self.load_file('resources/initial_prompts/initial_prompt_helper.txt')

        for index, level in enumerate(['level_1']):
            experiment = self.add_experiment(f'exp_{str(level)}_{self.language}')

            experiment['initial_prompt_seeker'] = prompt_seeker
            experiment['initial_prompt_helper'] = prompt_helper

            for j in range(len(start_words)):
                instance = self.add_game_instance(experiment, j)
                instance['starting_word'] = start_words[j]
                instance['target_word'] = target_words[j]
                instance['current_sentence_fragment'] = start_words[j]


if __name__ == '__main__':
    GetToThePointGameInstanceGenerator().generate()
