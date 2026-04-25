import traci

sumoBinary = r"D:\Eclipse\Sumo\bin\sumo-gui.exe"

sumoCmd = [
    sumoBinary,
    "-c", "osm.sumocfg",
    "--start"
]

traci.start(sumoCmd)

total_waiting_time = 0

for step in range(2000):
    traci.simulationStep()

    vehicles = traci.vehicle.getIDList()

    for v in vehicles:
        total_waiting_time += traci.vehicle.getWaitingTime(v)

print("BASELINE Total Waiting Time:", total_waiting_time)

traci.close()