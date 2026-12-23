"""A tiny "language model": it learns which word follows which."""

import random

text = """
django cat sat on the mat . the dog sat on the sofa .
django cat likes fish . the dog likes the ball .
django student likes python . a student writes code on the laptop .
django teacher likes clean code . the teacher writes on the board .
django bird sat on the tree .
the bird likes seeds .
a developer writes code on the computer .
a senior developer who likes clean code writes complex algorithms on the powerful laptop while drinking coffee . 
the hungry cat that sat on the soft mat quickly ate the fresh fish near the window . 
a dedicated student studies python every night because he wants to build smart artificial intelligence models .
"""

# 1. Learn: for every word, remember the words that came after it.
words = text.split()
next_words = {}
for i in range(len(words) - 1):
    word = words[i]
    if word not in next_words:
        next_words[word] = []
    next_words[word].append(words[i + 1])

print("After 'the' I have seen:", next_words["the"])

# 2. Write: start with one word and keep choosing a next word.
word = "the"
sentence = [word]
for i in range(8):
    if word not in next_words:
        break
    word = max(next_words[word], key=next_words[word].count)
    #word = random.choice(next_words[word])
    sentence.append(word)

print(" ".join(sentence))
