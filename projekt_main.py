from time import sleep, sleep_ms
from modulino import ModulinoPixels
from machine import Pin, UART
from random import randrange
from neopixel import NeoPixel

# demit mer d übersicht no hend vo wem mir welles material hend: 
# 1 Distanz + 1 Pixels von Johanna; 1 Distanz von Lorena, 2x "grove to lil cable" von Livia & Jeannine

# ------------- setting up network ----------------
import network, espnow

sta = network.WLAN(network.STA_IF)
sta.active(True)
e = espnow.ESPNow()
e.active(True)

# --------- setting up MP3 player --------------
uart = UART(1, baudrate=9600, tx=Pin('D1'), rx=Pin('D0'))

def send_command(cmd, param=0):
    data = [0xFF, 0x06, cmd, 0x00, (param >> 8) & 0xFF, param & 0xFF]
    checksum = 0xFFFF - sum(data) + 1
    uart.write(bytes([0x7E] + data + [(checksum >> 8) & 0xFF, checksum & 0xFF, 0xEF]))
    sleep_ms(100)

def play_mp3_folder(n): 
    send_command(0x12, n)

def play_track(file, volume = 30):
    set_volume(volume)
    play_mp3_folder(file[0])
    sleep(file[1]) # duration, second number in tuple

def set_volume(v): 
    send_command(0x06, v) # 0-30

def stop():
    send_command(0x16)

set_volume(20)


# --------- setting up components and variables ------------

# basic components (buttons, leds)
button_diff = Pin('D8', Pin.IN, Pin.PULL_UP)
button_lang_mode = Pin('A2', Pin.IN, Pin.PULL_UP)
button_start = Pin('A1', Pin.IN, Pin.PULL_UP)

# used to detect when the button is released
prev_diff = False
prev_lang_mode = False
prev_start = False

led_diff = ModulinoPixels(address=0x40)
led_lang = ModulinoPixels(address=0x41)
led_mode = ModulinoPixels(address=0x42)
all_leds = (led_diff, led_lang, led_mode)

# basic variables
current_round = 0
game_on = False
game_in_progress = False

# difficulty
current_diff = 1

# directions (independent of mode - mode changes which audio file is played - internally it just uses directions)
DIRECTIONS = (
    'front', 
    'right', 
    'back', 
    'left'
)

MODES = ('directions', 'colours')
LANGS = ('DE', 'EN', 'FR')

# languages and modes coupled (controlled by one button)
LANG_MODE = (
    ('DE', 'directions'), 
    ('DE', 'colours'),
    ('EN', 'directions'), 
    ('EN', 'colours'),
    ('FR', 'directions'), 
    ('FR', 'colours')
)

current_lang_mode = LANG_MODE[0]
current_lang = current_lang_mode[0]
current_mode = current_lang_mode[1]

# LEDs
BRIGHTNESS = 50
PIXELS = { # determines which lamps light up for each level (2 per level)
    1: (0, 1), 
    2: (2, 3),
    3: (4, 5),
    4: (6, 7)
}

led_colours = { # not used currently, but would allow for different LED colours to match different settings
    'green' : (30, 151, 30),
    'blue' : (30, 89, 151),
    'yellow' : (255, 201, 0),
    'amber' : (215, 118, 0),
    'red' : (193, 11, 11),
}

AUDIO_FILES = { 
    'other' : { # 'other' dictionary contains anything that isn't an instruction (such as "Vorne"), they're mainly sound effects/melodies
        'game_on' : (1, 1), # first number in tuple is track nr., second number is duration (how long system needs to wait for audio to finish)
        'game_off' : (2, 1),
        'success' : (3, 1), 
        'fail' : (4, 1), 
        'sequence_complete' : (5, 2),
        'game_complete' : (6, 2),
    },

    'DE': { # audio files are sorted by language, then by mode and then by exact direction. E.g. DE -> colours -> front => "Schwarz"
        'directions': {
            'front' : (10, 1),
            'right' : (11, 1),
            'back' : (12, 1),
            'left' : (13, 1),
        },
        'colours': {
            'front' : (14, 1),
            'right' : (15, 1),
            'back' : (16, 1),
            'left' : (17, 1),
        },
    },

    'EN' : {
        'directions': {
            'front' : (30, 1),
            'right' : (31, 1),
            'back' : (32, 1),
            'left' : (33, 1),
        },
        'colours': {
            'front' : (34, 1),
            'right' : (35, 1),
            'back' : (36, 1),
            'left' : (37, 1),
        },
    },

    'FR' : {
        'directions': {
            'front' : (50, 1.5),
            'right' : (51, 1.5),
            'back' : (52, 1.5),
            'left' : (53, 1.5),
        },
        'colours': {
            'front' : (54, 1.5),
            'right' : (55, 1.5),
            'back' : (56, 1.5),
            'left' : (57, 1.5),
        },
    }
}


# ----------- distance sensor functions (distance sensors set up in other file) -------------------

def check_input(direction):
    global sequence

    if not sequence: # if there isn't an active sequence -> stop here, don't check anything
        return
    elif direction == sequence[0]: # if the registered step matches the current step in the sequence (i.e. if step correct)
        sequence.pop(0) # remove that correct step from the sequence
        if not sequence: # if the sequence is then empty -> sequence complete
            sequence_completed()
        else: # if the sequence isn't empty -> there's still more steps
            print('Correct. Keep going.')
            play_track(AUDIO_FILES['other']['success'])
    else: # if the step is incorrect -> clear the sequence (a new one will be generated)
        sequence = None
        sequence_failed()

    if sequence == None: # not fully sure why this is here, too scared to remove it though in case it breaks something
        sleep(1)

def check_remote_steps(): # check for any registered steps from other arduino 
    while True:
        mac, msg = e.recv(0)
        if msg is None:
            break
        direction = msg.decode()
        if direction in DIRECTIONS:
            check_input(direction)

def flush_steps(): # disregard any steps that were registered while audio was playing
    while e.recv(0)[1] is not None:
        pass

# sequence setup
sequence = None # initial sequence should be empty/none (could also be sequence = [])

BASIC_SEQUENCE = (1, 1, 2, 2, 3) # how many instructions per sequence/round

SEQUENCE_ADDENDS = { # how many additional instructions per sequence/round, depending on difficulty
    1: 0, 
    2: 1,
    3: 2,
    4: 3,
}

# ----------- setting up LED strip ------------------

# increasing power for that pin. Jetzt ischs gföhrlich
level_shift = Pin("D4", Pin.OUT)
level_shift.on()

MAX_LEDS = 9 # how many LEDs should be on once all rounds are complete

led_strip = NeoPixel(Pin("D5"), MAX_LEDS) 

def update_led_strip():
    percent = current_round / len(BASIC_SEQUENCE) * 100 
    led_count = int(percent / 100 * MAX_LEDS)
    led_strip.fill((0,0,0)) # clear all LEDs first
    for i in range(led_count):
        led_strip[i] = (30,30,30)
    led_strip.write()


#------------ pixels functions ---------------

def reset_all_leds(leds = all_leds): # clearing all LEDs
    for led in leds:
        led.clear_all()
        led.show()

def set_leds(led, n, colour = (255, 255, 255)): # setting corresponding LED for each setting. Default value (white) for colour if nothing specified
    led.clear_all()
    for i in PIXELS[n]:
        led.set_rgb(i, colour[0], colour[1], colour[2], BRIGHTNESS)
    led.show()


# ------------ buttons functions ----------------

LONG_PRESS_TICKS = 10 # how many ticks count as a long press (used for on/off button)
hold_counter = 0 # counts how long the button is held
long_fired = False # makes sure that no short press is registered straight after a long press

def check_all_buttons():
    global prev_diff, prev_lang_mode, prev_start, long_fired, hold_counter, game_on

    # checks for when the buttons is released, only if game is on and there is no active sequence
    if prev_diff and button_diff.value() == 1 and game_on and not sequence:
        choose_diff()
    prev_diff = (button_diff.value() == 0)

    if prev_lang_mode and button_lang_mode.value() == 1 and game_on and not sequence:
        choose_lang_mode()
    prev_lang_mode = (button_lang_mode.value() == 0)

    # first checks for long press
    if button_start.value() == 0:
        hold_counter += 1 # increases counter while button is pressed
        print(hold_counter)
        if hold_counter == LONG_PRESS_TICKS and not long_fired: # once counter reaches threshold -> long press
            long_fired = True # set to True, so that it doesn't immediately trigger a short press as well
            turn_game_on_or_off()
    else: 
        if hold_counter > 0 and not long_fired and game_on and not sequence: # if released before long press (only if game on and no active sequence)
            start_game()
        hold_counter = 0 # once button released -> counter reset and long_fired set to False -> next press can be detected
        long_fired = False
 

def choose_diff():
    global current_diff
    if game_in_progress:
        return # if game in progress -> settings musn't change -> do nothing
    else:
        # setting difficulty
        if current_diff == 4:
            current_diff = 1
        else:
            current_diff += 1
        print(f'current difficulty: {current_diff}')

        # setting lights:
        set_leds(led_diff, current_diff)


def choose_lang_mode():
    global current_lang, current_mode, current_lang_mode
    if game_in_progress:
        return
    else: 
        index = LANG_MODE.index(current_lang_mode)
        if index == len(LANG_MODE) - 1:
            current_lang_mode = LANG_MODE[0] # cycle back to first option, if at the last option
        else:
            current_lang_mode = LANG_MODE[index+1] # otherwise: go to next option
        print(f'current language and mode: {current_lang_mode}')

        current_lang = current_lang_mode[0] # lang_mode is a tuple -> separating it into language and mode
        current_mode = current_lang_mode[1]

        # setting lights:
        set_leds(led_lang, LANGS.index(current_lang) + 1)
        set_leds(led_mode, MODES.index(current_mode) + 1)

def turn_game_on_or_off():
    global game_on, sequence, game_in_progress, current_round
    play_track(AUDIO_FILES['other']['game_on'])

    if not game_on: # if the game is off -> turn lights on
        game_on = True
        set_leds(led_mode, 1)
        set_leds(led_lang, 1)
        set_leds(led_diff, 1)
    else: # if game on -> turn lights off, clear sequence, reset everything 
        game_on = False
        current_round = 0
        sequence = None
        game_in_progress = False 
        reset_all_leds()
        update_led_strip()


# ------- actual game ---------------

def start_game():
    global game_in_progress
    game_in_progress = True
    create_sequence() # create the first sequence
    update_led_strip() # clear led strip if it was still on from previous game


def create_sequence():
    global sequence
    sequence = [] # clear sequence if not already empty (which it should be, but just to be sure)
    previous_x = None # reset the "memory" of the last step added
    print(f' round: {current_round+1} of {len(BASIC_SEQUENCE)}')
    while len(sequence) < (BASIC_SEQUENCE[current_round] + SEQUENCE_ADDENDS[current_diff]): # while length of sequence is smaller than length it should be (according to round and difficulty)
        x = randrange(4)
        if x != previous_x: # only add it to the sequence if it's not the same as the previous step. No repeats allowed.
            sequence.append(DIRECTIONS[x])
            previous_x = x # we remember which step was added, in order to check that we don't have two of the same in a row
    print(sequence)

    for n in sequence: # translate the sequence into audio that the player can hear
        play_track(AUDIO_FILES[current_lang][current_mode][n])


def sequence_completed():
    global current_round, game_in_progress
    if current_round < len(BASIC_SEQUENCE) - 1: # if we still have >= 1 round(s) to go (i.e. if game not complete yet)
        play_track(AUDIO_FILES['other']['sequence_complete'])
        current_round += 1
        update_led_strip() # increase nr of lamps shining in led strip
        sleep(1)
        create_sequence() # create next sequence
    else: # if we've completed all rounds/sequences
        play_track(AUDIO_FILES['other']['game_complete'])
        current_round += 1
        update_led_strip()
        current_round = 0 # game complete -> reset variables
        game_in_progress = False 

def sequence_failed():
    play_track(AUDIO_FILES['other']['fail'])
    sleep(1)
    create_sequence() # if wrong -> create a new sequence for the same round


# --------- reset all components when game first started ----------

reset_all_leds() # once when turning on Arduino and then again when game over/"turned off"
update_led_strip() # reset LED strip when first starting program, as round = 0, the led strip will be cleared 

# ----------------
while True:
    check_all_buttons() # check for input from any of the buttons
    check_remote_steps() # check for signals from other arduino
    sleep(0.05)



# -------------------------------------------------
# --------------- CODE GRAVEYARD ------------------


# led_strip[0] = (30, 30, 30)
# led_strip[1] = (30, 30, 30)
# led_strip.write()
# sleep(2)
# led_strip[2] = (30, 30, 30)
# led_strip[3] = (30, 30, 30)
# led_strip.write()
# sleep(2)
# led_strip.fill((0, 0, 0))
# led_strip.write()


# def check_input_old(user_move):
#     global sequence, round
#     if sequence == None:
#         print('Not active')
#         return 'Not active'

#     elif sequence[0] in user_move:
#         print('correct')
#         sequence.pop(0)
#         if not sequence: # when sequence is done
#             round += 1
#             return 'Correct. Sequence complete'
#         return 'Correct. Keep going.'
    
#     else:
#         print('incorrect')
#         sequence = None
#         # play fail sound
#         return 'Incorrect. New sequence.'

# def whole_stage(): # not used currently
#     global current_diff, level, round

#     while round != len(basic_sequence):
#         # create sequence
#         create_sequence()
        
#         # check user input
#         while sequence:
#             sdf = input('Give me a direction')
#             check_input(sdf)

#     # when whole stage is done
#     round = 0
#     if current_diff < 4:
#         current_diff += 1
#         print(f' difficulty: {current_diff}')
#         whole_stage() # start process again but with higher difficutly
    

# def minimum_distance_hit(dist): # not used currently
#     global dist_front, dist_right, dist_back, dist_left
#     if dist.distance != None and dist.distance < 50:
#         sleep(1)
#         if dist.distance != None and dist.distance < 50:
#             user_input = dist 

#     if user_input:
#         return check_input(user_input)


# class dist(ModulinoDistance): # moved to the second script on the other arduino
#     def __init__(self, direction, *args, **kwargs):
#         self.direction = direction
#         # self.colour = colour
#         super().__init__(*args, **kwargs) # copy all parameters from parent class

#     # checking input 
#     def check_input(self):
#         global sequence

#         if not sequence: # if game not active
#             print('Not active.')
        
#         elif self.direction == sequence[0]: # if step correct
#             sequence.pop(0) # remove correct move from sequence
#             if not sequence: # if nothing left in sequence -> sequence complete
#                 sequence_completed()
#             else:
#                 print('Correct. Keep going.')
#                 play_track(audio_files['other']['success'])
        
#         else:  # if step is wrong
#             sequence = None # sequence reset
#             sequence_failed()
        
#         # self.wait_for_user_to_leave() # wait for user to get off the step again

#         if sequence == None: # if a new sequence needs to be started
#             sleep(1)

#     # checking to see if minimum distance has been reached
#     def check_for_step(self, distance_threshold = 10, waiting_period = False):
#         global previous_step
#         if self.distance != None and self.distance < distance_threshold and previous_step != self.direction:
#             if not waiting_period:
#                 sleep(1) # waiting period
#                 # print('distance = ', self.distance)
#                 self.check_for_step(waiting_period = True) # calling function twice so that waiting_period is enforced
#             elif self.distance != None and self.distance < distance_threshold:
#                 # print('new_distance = ', self.distance)
#                 previous_step = self.direction
#                 self.check_input()

#     # wait until user steps off the step, before detecting the next step or starting a new sequence
#     def wait_for_user_to_leave(self, DISTANCE_THRESHOLD = 100):
# # !!!!!!!!!!   this ain't fucking working
#         while self.distance != None and self.distance < DISTANCE_THRESHOLD:
#             pass
#         sleep(1)
#         if self.distance == None or self.distance > DISTANCE_THRESHOLD:  # this is still wrong
#             print('User has left the step.')

# dist_front = dist(directions[0], hub_port=hub.get_port(7))
# dist_right = dist(directions[1], hub_port=hub.get_port(6))
# dist_back = dist(directions[2], hub_port=hub.get_port(3))
# dist_left = dist(directions[3], hub_port=hub.get_port(2))
# all_distance_sensors = (dist_front, dist_right, dist_back, dist_left)