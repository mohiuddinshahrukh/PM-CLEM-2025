import os
import json
import random
import logging

from clemcore.clemgame import GameInstanceGenerator

logger = logging.getLogger(__name__)

N_INSTANCES = 1
# Seed for reproducibility
random.seed(73128361)


class GetToThePointGameInstanceGenerator(GameInstanceGenerator):
    def __init__(self):
        super().__init__(os.path.dirname(__file__))

    def on_generate(self):
        start_words = self.load_file('resources/start_words.txt').strip('\n').split('\n')
        target_words = self.load_file('resources/target_words.txt').strip('\n').split('\n')
        prompt_seeker = self.load_file('resources/initial_prompts/initial_prompt_seeker.txt')
        # Current sentence is at the start empty
        # print('start_words: ', start_words)
        current_sentence_fragment = ''
        for index in range(len(start_words)):
            print("starting_word: ", start_words[index])
            experiment = self.add_experiment(str(index))
            instance = self.add_game_instance(experiment, index)
            instance['starting_word'] = start_words[index]
            instance['target_word'] = target_words[index]
            instance['initial_prompt_seeker'] = prompt_seeker
            instance['current_sentence_fragment'] = current_sentence_fragment


if __name__ == '__main__':
    GetToThePointGameInstanceGenerator().generate()
