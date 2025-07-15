# Get to the Point
# Developed by Shahrukh Mohiuddin & Uday Bhaskar

**Get to the Point** is a cooperative word-association game inspired by the Clembench framework. Players take turns guiding each other from a starting word to a target word by giving clues—without mentioning either word directly!

This repo contains the code for playing the game (human-human or AI-human), including customizable game-master logic, player strategies, and evaluation.

---

## 🧩 Game Overview

* **Goal**: Help your teammate guess the *target* word starting from a *start* word by giving indirect but meaningful clues.
* **Players**: 2+ (can be played with humans or bots).
* **Levels**: Pairs are categorized by conceptual similarity (low / medium / high).
* **Framework**: Built on top of Clembench’s dialogue-game architecture for easy extensibility.

---

## 🚀 How to Play

1. Choose a **start** and **target** word.
2. The *Seeker* must reach the target by guessing intermediate words.
3. The *Guide* gives clues after each guess, but can't say the start or target directly.
4. The round ends when the target is guessed (success) or the maximum number of turns runs out (failure).
5. Scoring rewards fewer hints and closer semantic moves.

Example:

* Start: **desert**
* Target: **arid**
* Clues might go:

  * Guide: "Very dry"
  * Seeker: "dry"
  * Guide: "Even more extreme"
  * Seeker: "arid" ✅

---

## 📦 Features

* Predefined word pairs with similarity scores
* Low, medium, high conceptual link categories
* Modular game-master and player architecture
* Supports human-human and AI-human modes
* Easily extensible with new clue strategies

---

## 🗂️ Repository Structure

```
.
├── gamemaster.py     # GameMaster logic
├── player.py         # Player (Seeker / Guide) logic
├── data/             # Word-pair datasets
├── README.md         # You're reading it!
└── requirements.txt  # Dependencies
```

---

## ⚙️ Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/YOUR_USERNAME/get-to-the-point.git
   cd get-to-the-point
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

---

## 💻 Usage

Run a basic game:

```bash
python main.py
```

Or run in interactive mode:

```bash
python main.py --interactive
```

Example of importing in Python:

```python
from gamemaster import DialogueGameMaster
master = DialogueGameMaster(word_pairs)
master.play()
```

---

## 🛠️ Customization

You can:

* Add your own word pairs to `/data`.
* Implement new Guide/Seeker strategies in `player.py`.
* Tweak turn limits and scoring in `gamemaster.py`.

---

## 🌐 Credits

* Inspired by the [Clembench framework](https://github.com/clembench/clembench).
* Developed by \[Shahrukh und Uday].

---

## 📜 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---
