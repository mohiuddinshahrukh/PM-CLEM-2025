import nltk
from nltk.corpus import wordnet, brown
from nltk.probability import FreqDist
import string
import random
import os
import spacy

nlp_de = spacy.load("de_core_news_sm")


WORDS_PER_FILE = 100  

def setup_nltk():
    """Download required NLTK data"""
    try:
        nltk.data.find('corpora/wordnet')
        nltk.data.find('corpora/brown')
    except LookupError:
        print("Downloading required NLTK data...")
        nltk.download('wordnet')
        nltk.download('brown')
        nltk.download('omw-1.4')

def get_word_frequency_dict():
    """Create frequency dictionary from Brown corpus"""
    print("Building word frequency dictionary...")
    brown_words = [word.lower() for word in brown.words() if word.isalpha()]
    freq_dist = FreqDist(brown_words)
    return freq_dist

def calculate_word_difficulty(word, freq_dist):
    """Calculate difficulty score based on length, frequency, and syllables"""
    length_score = len(word) / 10.0
    word_freq = freq_dist.get(word.lower(), 0)
    max_freq = max(freq_dist.values())
    frequency_score = 1 - (word_freq / max_freq) if max_freq > 0 else 1
    vowels = 'aeiouAEIOU'
    syllable_count = sum(1 for char in word if char in vowels)
    syllable_count = max(1, syllable_count)
    syllable_score = syllable_count / 5.0
    difficulty = (length_score * 0.3 + frequency_score * 0.5 + syllable_score * 0.2)
    return difficulty

def get_wordnet_nouns(min_length=3, max_length=12):
    """Extract only nouns from WordNet with filtering"""
    print("Extracting nouns from WordNet...")
    words = set()
    for synset in wordnet.all_synsets(pos=wordnet.NOUN):
        for lemma in synset.lemmas():
            word = lemma.name().replace('_', ' ')
            if (' ' not in word and 
                min_length <= len(word) <= max_length and 
                word.isalpha() and 
                word.islower()):
                words.add(word)
    return list(words)

def categorize_words_by_difficulty(words, freq_dist):
    """Categorize words into easy, medium, hard based on difficulty scores"""
    print("Calculating difficulty scores...")
    word_scores = [(word, calculate_word_difficulty(word, freq_dist)) for word in words]
    word_scores.sort(key=lambda x: x[1])
    total_words = len(word_scores)
    easy_end = total_words // 3
    medium_end = 2 * total_words // 3
    easy_words = [word for word, _ in word_scores[:easy_end]]
    medium_words = [word for word, _ in word_scores[easy_end:medium_end]]
    hard_words = [word for word, _ in word_scores[medium_end:]]
    return easy_words, medium_words, hard_words

def filter_and_sample_words(words, min_len=3, max_len=None):
    """Filter words by length and sample randomly"""
    if max_len is None:
        max_len = float('inf')
    filtered = [w for w in words if min_len <= len(w) <= max_len]
    if len(filtered) > WORDS_PER_FILE:
        filtered = random.sample(filtered, WORDS_PER_FILE)
    return sorted(filtered)

def ensure_resources_directory():
    """Create resources directory in the same folder as this script"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    resources_dir = os.path.join(script_dir, 'resources')
    if not os.path.exists(resources_dir):
        os.makedirs(resources_dir)
        print(f"Created resources directory at {resources_dir}")
    return resources_dir

def generate_word_files():
    """Main function to generate difficulty-based word files"""
    setup_nltk()
    resources_dir = ensure_resources_directory()
    freq_dist = get_word_frequency_dict()
    all_words = get_wordnet_nouns()
    print(f"Found {len(all_words)} nouns in WordNet")
    easy_words, medium_words, hard_words = categorize_words_by_difficulty(all_words, freq_dist)
    easy_final = filter_and_sample_words(easy_words, min_len=3, max_len=6)
    medium_final = filter_and_sample_words(medium_words, min_len=5, max_len=8)
    hard_final = filter_and_sample_words(hard_words, min_len=6, max_len=12)

    en_files_data = [
        (os.path.join(resources_dir, 'low_level_words_en.txt'), easy_final, 'Low Level'),
        (os.path.join(resources_dir, 'medium_level_words_en.txt'), medium_final, 'Medium Level'),
        (os.path.join(resources_dir, 'high_level_words_en.txt'), hard_final, 'High Level')
    ]
    
    for filename, word_list, difficulty in en_files_data:
        with open(filename, 'w') as f:
            for word in word_list:
                f.write(word + '\n')
        print(f"Generated {filename} with {len(word_list)} words")
        if word_list:
            avg_length = sum(len(w) for w in word_list) / len(word_list)
            print(f"  Average length: {avg_length:.1f} letters")
            print(f"  Sample words: {', '.join(word_list[:5])}")
    
    generate_german_word_files(resources_dir)


def is_german_noun(word):
    doc = nlp_de(word)
    for token in doc:
        if token.pos_ == "NOUN":
            return True
    return False

def generate_german_word_files(resources_dir):
    try:
        print("Trying translation with deep-translator...")
        german_words = translate_english_to_german_deep_translator(resources_dir)
        if german_words and len(german_words) >= 10:
            print(f"Successfully translated {len(german_words)} words with deep-translator")
            process_german_words(german_words, resources_dir)
            return
    except ImportError:
        print("deep-translator library not available. Install with: pip install deep-translator")
    except Exception as e:
        print(f"Error with deep-translator: {e}")

def translate_english_to_german_deep_translator(resources_dir):
    try:
        from deep_translator import GoogleTranslator
        translator = GoogleTranslator(source='en', target='de')
        english_words = []
        for file in [
            os.path.join(resources_dir, 'low_level_words_en.txt'),
            os.path.join(resources_dir, 'medium_level_words_en.txt'),
            os.path.join(resources_dir, 'high_level_words_en.txt')
        ]:
            english_words.extend(load_word_list(file))

        #english_words = english_words[:WORDS_PER_FILE * 3]  # Optional: limit
        german_words = []
        print(f"Translating {len(english_words)} English words to German...")
        for word in english_words:
            try:
                german_word = translator.translate(word).lower().strip()
                if (is_german_noun(german_word)):
                    german_words.append(german_word)
                import time
                time.sleep(0.05)
            except Exception:
                continue
        return list(set(german_words))
    except ImportError:
        return []

def process_german_words(german_words, resources_dir):
    """Process German words and create difficulty-based files"""
    german_words.sort(key=len)
    seen = set()
    unique_words = []
    for word in german_words:
        if word not in seen:
            seen.add(word)
            unique_words.append(word)
    german_words = unique_words
    easy_de = [w for w in german_words if 3 <= len(w) <= 5][:WORDS_PER_FILE]
    medium_de = [w for w in german_words if 6 <= len(w) <= 8][:WORDS_PER_FILE]
    hard_de = [w for w in german_words if 9 <= len(w) <= 12][:WORDS_PER_FILE]
    remaining = [w for w in german_words if w not in easy_de + medium_de + hard_de]
    if len(easy_de) < WORDS_PER_FILE and remaining:
        needed = WORDS_PER_FILE - len(easy_de)
        easy_de.extend(remaining[:needed])
        remaining = remaining[needed:]
    if len(medium_de) < WORDS_PER_FILE and remaining:
        needed = WORDS_PER_FILE - len(medium_de)
        medium_de.extend(remaining[:needed])
        remaining = remaining[needed:]
    if len(hard_de) < WORDS_PER_FILE and remaining:
        needed = WORDS_PER_FILE - len(hard_de)
        hard_de.extend(remaining[:needed])
    de_files_data = [
        (os.path.join(resources_dir, 'low_level_words_de.txt'), easy_de, 'Low Level'),
        (os.path.join(resources_dir, 'medium_level_words_de.txt'), medium_de, 'Medium Level'),
        (os.path.join(resources_dir, 'high_level_words_de.txt'), hard_de, 'High Level')
    ]
    for filename, word_list, difficulty in de_files_data:
        with open(filename, 'w', encoding='utf-8') as f:
            for word in word_list:
                f.write(word + '\n')
        print(f"Generated {filename} with {len(word_list)} words")
        if word_list:
            avg_length = sum(len(w) for w in word_list) / len(word_list)
            print(f"  Average length: {avg_length:.1f} letters")
            print(f"  Sample words: {', '.join(word_list[:5])}")

def load_word_list(filename):
    """Helper function to load words from generated files"""
    words = []
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                words.append(line)
    return words

if __name__ == "__main__":
    generate_word_files()
    print("\nAll word files generated successfully!")
