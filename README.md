# SenoMemo
A memory and movement game for seniors.

## Concept: 
"SenoMemo ist ein Spiel, welches Senior:innen geistig und körperlich fit hält, indem sie sich spielerisch Anweisungen merken und diese anschliessend ausführen, sodass sie die Freude an der Bewegung nie verlieren.​"

(translation: "SenoMemo is a game, which seniors ghostly and bodily fit holds, in them they themselves gamely orders remember and those onclosing outguide, so that they the joy at the movement never lose.")

## Settings:
- Language (German, English, French)
- Mode (direction or colour)
- Difficulty (I-IV)

## How to use:
**Setup:**\
<img width="3201" height="2249" alt="20261207_143138~2" src="https://github.com/user-attachments/assets/6d9ef22e-7eea-492d-9ae0-d764f8150f54" />
Turn on the box by pressing and holding the button on the top left until you hear the start-jingle and the lights turn on. 
Configure the settings by using the two buttons on the bottom. The left one controls the difficulty, the right one cycles through the language and mode. The lights indicate which settings are currently selected.


**Game:**\
Once you are happy with the settings you selected, short press the top left button again to start the game.
You will hear a sequence of steps (e.g. "Left", "Front", "Back", "Left"). Your job is to remember the sequence and then perform the steps in the correct order. You will get auditory feedback after each step telling you whether it was correct. If it's correct, keep going. If you get a step wrong, you fail the sequence and you will be given a new sequence to remember.

Once you've successfully completed a sequence, you will hear the corresponding success-jingle and be given a new sequence. The length of the sequences increases as the game goes on and also depends on your selected difficulty (the harder, the longer the sequences).

When you've completed all sequences in the game, you will hear yet another jingle which informs you that you've completed the game.

Then you can reconfigure your settings and play again, or turn off the game by long-pressing the top left button. The game can be turned of at any point, even during an active sequence, by long-pressing. 

## Requirements
**Hardware:**
- 2x arduino
- 4x modulino distance
- mp3-player + speaker
- 3x modulino pixels
- 3x buttons
- 1x led-strip
- modulino hub
- a bunch of cables
- a power source for each arduino

## How to build 
Ideally don't.

Otherwise:\
**Steps:**
- plug all distance sensors into the corresponding hub slots
- connect the hub to the secondary arduino (runs projekt_distance.py)
- put the distance sensors undearneath the steps with the holes
- troubleshoot for a solid 30min because the wires are incredibly finicky
<img width="941" height="681" alt="image" src="https://github.com/user-attachments/assets/fe685b33-20fd-4b61-bd99-8c5716a91a5c" />

**Box/Controls:**
- daisy-chain all pixels, connect to main ardunio (runs projekt_main.py)
- connect led-strip to arduino
- connect all buttons to arduino 
- connect mp3 player to arduino
- put buttons, pixels and led-strip into correct location
- make everything look pretty
<img width="900" alt="20261207_143138~2" src="https://github.com/user-attachments/assets/6d9ef22e-7eea-492d-9ae0-d764f8150f54" />

