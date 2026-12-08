import network, espnow
from time import sleep
from modulino import ModulinoDistance, ModulinoHub

MAIN_MAC = bytes.fromhex('ecda3b54d41c') # other (main) arduino
DISTANCE_THRESHOLD = 10 # distance that counts as a step (in cm)

# --------- wireless setup ---------
sta = network.WLAN(network.STA_IF)
sta.active(True)
e = espnow.ESPNow()
e.active(True)

try: # in case peer has alredy been added. Would throw an error otherwise
    e.add_peer(MAIN_MAC) 
except OSError:
    pass

# -------------------------
directions = (
    'front',
    'right',
    'back',
    'left'
)

class dist(ModulinoDistance): # class inherits from ModulinoDistance (child class gets additional methods)
    def __init__(self, direction, *args, **kwargs):
        self.direction = direction
        self.sent = False # used to make sure it doesn't send the same step twice in a row just because the user hasn't stepped off yet
        super().__init__(*args, **kwargs) # copy all arguments from parent class (without knowing them)

    def read_distance(self):
        try:
            return self.distance
        except TypeError:
            return None

    # checking to see if minimum distance has been reached
    def check_for_step(self, distance_threshold = DISTANCE_THRESHOLD, waiting_period = False):
        distance = self.read_distance()
        if distance is None or distance >= distance_threshold:
            self.sent = False # user has left the step -> can be activated again
        elif self.sent: # already sent step, wait until user gets off step
            pass
        elif not waiting_period: # if we haven't waited yet
            sleep(0.5) # waiting period
            self.check_for_step(distance_threshold, waiting_period = True) # call the function again, this time with waiting_period = True, so that we don't wait a second time
        else: # if waiting_period == True
            self.sent = True # step has already been registered -> don't send again
            e.send(MAIN_MAC, self.direction) # send the registered step to the main arduino -> will be checked for correctness
            print('sent', self.direction)

# ------------- initiating components --------------
hub = ModulinoHub()

dist_front = dist(directions[0], hub_port=hub.get_port(7))
dist_right = dist(directions[1], hub_port=hub.get_port(2))
dist_back = dist(directions[2], hub_port=hub.get_port(3))
dist_left = dist(directions[3], hub_port=hub.get_port(6))

all_distance_sensors = (dist_front, dist_right, dist_back, dist_left)

# --------- main loop - constantly check for steps ---------
while True:
    for distance_sensor in all_distance_sensors:
        distance_sensor.check_for_step()
    sleep(0.05)