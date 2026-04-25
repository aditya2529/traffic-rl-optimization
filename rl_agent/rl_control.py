import traci
import random

# -------------------------------
# SUMO PATH (GUI version)
# -------------------------------
sumoBinary = r"D:\Eclipse\Sumo\bin\sumo-gui.exe"

sumoCmd = [
    sumoBinary,
    "-c", "osm.sumocfg",
    "--start"   # auto start simulation
]

traci.start(sumoCmd)

# -------------------------------
# STEP 1: Build traffic
# -------------------------------
for _ in range(100):
    traci.simulationStep()

# -------------------------------
# STEP 2: Find best junction
# -------------------------------
tls_list = traci.trafficlight.getIDList()

best_tls = tls_list[0]
max_queue = -1

for tls in tls_list:
    lanes = traci.trafficlight.getControlledLanes(tls)

    total_queue = sum(
        traci.lane.getLastStepHaltingNumber(lane)
        for lane in lanes
    )

    if total_queue > max_queue:
        max_queue = total_queue
        best_tls = tls

print("Selected BEST junction:", best_tls)

tls_id = best_tls

# -------------------------------
# STEP 3: RL setup
# -------------------------------
logic = traci.trafficlight.getAllProgramLogics(tls_id)[0]
num_phases = len(logic.phases)

Q = {}

alpha = 0.1
gamma = 0.9
epsilon = 0.15
PHASE_DURATION = 10

def get_queue():
    lanes = traci.trafficlight.getControlledLanes(tls_id)
    return sum(
        traci.lane.getLastStepHaltingNumber(lane)
        for lane in lanes
    )

def get_waiting_time():
    lanes = traci.trafficlight.getControlledLanes(tls_id)
    return sum(
        traci.lane.getWaitingTime(lane)
        for lane in lanes
    )

# -------------------------------
# STEP 4: RL LOOP
# -------------------------------
total_waiting_time = 0
current_action = 0

for step in range(1000):

    traci.simulationStep()

    vehicles = traci.vehicle.getIDList()
    for v in vehicles:
        total_waiting_time += traci.vehicle.getWaitingTime(v)

    state = get_queue()

    if state not in Q:
        Q[state] = [0] * num_phases

    if step % PHASE_DURATION == 0:

        if random.random() < epsilon:
            action = random.randint(0, num_phases - 1)
        else:
            action = Q[state].index(max(Q[state]))

        current_action = action
        traci.trafficlight.setPhase(tls_id, action)

    new_queue = get_queue()
    waiting_time = get_waiting_time()

    if new_queue not in Q:
        Q[new_queue] = [0] * num_phases

    reward = (state - new_queue) - 0.001 * waiting_time

    Q[state][current_action] += alpha * (
        reward + gamma * max(Q[new_queue]) - Q[state][current_action]
    )

    print(f"Step {step}, Queue {state}, Action {current_action}, Reward {reward}")

# -------------------------------
# FINAL OUTPUT
# -------------------------------
print("\n==============================")
print("FINAL RESULT")
print("RL Total Waiting Time:", total_waiting_time)
print("==============================\n")

input("Press Enter to close...")  # keeps window open

traci.close()