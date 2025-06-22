import language_tool_python
import time

class GrammarChecker:
    
    def __init__(self, language='en-US', delay_seconds=0.25):
        
        self.language = language
        self.delay_seconds = delay_seconds

    def check_sentence_grammar(self, sentence):
        
        tool = language_tool_python.LanguageToolPublicAPI(self.language)
        matches = []
        try:
            matches = tool.check(sentence)
        except language_tool_python.utils.RateLimitError:
            print(f"Warning: Rate limit exceeded for sentence: '{sentence}'. Skipping check.")
        except Exception as e:
            print(f"An unexpected error occurred while checking sentence '{sentence}': {e}")
        finally:
            time.sleep(self.delay_seconds)
        return matches