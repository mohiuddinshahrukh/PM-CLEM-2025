
import string
import math
import random

from clemcore.clemgame import GameInstanceGenerator
# set the name of the game in the script, as you named the directory
# this name will be used everywhere, including in the table of results

GAME_NAME='get_to_the_point'

# we will create 1 instances for each experiment; vary this as you wish
N_INSTANCES = 1

# if the generation involves randomness, remember to set a random seed
SEED = 123

class GetToThePointGameInstanceGenerator(GameInstanceGenerator):
    def __init__(self):
        # always do this to initialise GameInstanceGenerator
        super().__init__(GAME_NAME)
    
    # define on_generate, a mandatory method
    def on_generate(self):
        # get the list of topics, which will be our experiments
        
        # start_words = self.load_file(f"resources/target_words/txt").strip('\n').split('\n')
        # target_words = self.load_file(f'./resources/target_words.txt').strip('\n').split('\n')
      
        start_words = ['police']
        target_words = ['criminals']
      
        
        # get the prompts for player a and player b
        # we'll keep the prompts fixed in all instances, replacing only the
        # necessary slots (but you can do it differently)
        # E:\UNI\Semester 4\PM1\Clem_OLD_template\clemgame-template\clembench\get_to_the_point\resources\start_words.txt
        # prompt_a = self.load_template('resources/initial_prompts/initial_helper')
        # prompt_b = self.load_template('resources/initial_prompts/initial_seeker')

        prompt_seeker = '''### Game Description
You are playing "Get to the Point", a collaborative multiplayer game. Your role is the Seeker. Your primary objective is to guess a secret 'Target Word' that the other players (Helpers) know. They will help you by building a sentence, clue by clue.

### Game Rules for Seeker
(a) You do NOT know the Target Word.
(b) You will start the game by providing a single 'Starting Word'. This word will form the beginning of a sentence.
(c) 'Helper' players will take turns adding 1 to 3 words to the current sentence.
(d) The sentence built by the Helpers is designed to guide you to guess the Target Word within the context of that sentence.
(e) After each addition by a Helper, you will be shown the updated sentence fragment and you must try to guess the Target Word.
(f) Your guess must be the exact Target Word. Synonyms or related words are considered incorrect.
(g) **End Condition:** The game continues until you correctly guess the Target Word.

### Output Format
To begin the game, please provide your 'Starting Word'.
Respond with ONLY the single word you choose.
For example, if you choose "The", your response should be:
The'''
        prompt_helper = '''### Game Description
You are playing a collaborative multiplayer game. Your role is a Helper. Your objective is to help the 'Seeker' player guess a secret 'Target Word'. You will do this by strategically adding words to a sentence initiated by the Seeker.

The Target Word for this game, which you must help the Seeker guess, is:
**{target_word}**

### Game Rules for Helper
(a) You know the Target Word: "{target_word}".
(b) The Seeker does NOT know the Target Word.
(c) **Crucial Rule:** You must NOT reveal the Target Word "{target_word}" or its direct synonyms to the Seeker at any point. Doing so means the game objective is not met from your side.
(d) The Seeker will provide a 'Starting Word'.
(e) When it is your turn, you will receive the current sentence fragment.
(f) You must add 1 to 3 words to the END of the current sentence fragment.
(g) Your added words must ensure the resulting sentence is coherent and grammatically correct.
(h) Your additions should subtly and cleverly guide the Seeker towards guessing the Target Word "{target_word}" as quickly as possible.
(i) **Collaborative Goal:** Your aim is to help the Seeker win by guessing the word.

### Output Format
This is an initialization prompt. You have been informed of your role and the Target Word.
You will be prompted again when it is your turn to add words. No response is needed now other than internalizing this information.
(For system simulation, you might acknowledge: Understood. Ready.)
        '''

        # building the file, one experiment at a time
         
        experiment = self.add_experiment('basic')
        
        # build N_INSTANCES instances for each experiment
        for game_id in range(N_INSTANCES):
            # set the parameters
            # here we do it randomly, but that can also be read from a file
            # one of the first 5 letters in the alphabet
            start_word = start_words[0]
            target_word=target_words[0]
            # up to 8 turns, so that we don't run out of letters
            n_turns = random.randint(3, 8)
            # create a game instance, using a game_id counter/index
            instance = self.add_game_instance(experiment, game_id)
            # populate the game instance with its parameters
            instance['start_word'] = start_word
            instance['target_word'] = target_word
            instance['n_turns'] = n_turns
            instance['prompt_seeker'] = prompt_seeker
            instance['prompt_helper'] = prompt_helper

    # an additional method, specific for our example
    # def create_prompt(self,
    #                   start_word: str,
    #                   target_word: str,
    #                   prompt: str,
    #                   n_turns: int) -> str:
    #     """Replace a prompt template with slot values."""
    #     text = string.Template(prompt).substitute(start_word=start_word, target_word=target_word,
    #                                               nturns=n_turns)
    #     return text


if __name__ == '__main__':
    random.seed(SEED)
    # always call this, which will actually generate and save the JSON file
    GetToThePointGameInstanceGenerator().generate()