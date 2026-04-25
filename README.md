# 🚦 Traffic Signal Optimization using Reinforcement Learning

## 📌 Problem Statement
Traditional traffic signals use fixed timers, which do not adapt to real-time traffic conditions. This leads to increased waiting time, congestion, and inefficiency.

---

## 💡 Solution
This project implements a **Q-Learning based Reinforcement Learning model** to dynamically control traffic signals using **SUMO (Simulation of Urban Mobility)** and **TraCI**.

---

## 🧠 Approach

### State
- Traffic conditions at junction (e.g., vehicle count / queue)

### Action
- Selecting traffic signal phase

### Reward
- Based on **reduction in total waiting time**

---

## 🛠️ Tech Stack
- Python
- SUMO (Simulation of Urban Mobility)
- TraCI (Traffic Control Interface)

---

## 📂 Project Structure
traffic-rl-optimization/
│
├── sumo_env/ # SUMO network & config files
├── rl_agent/ # RL logic (Q-learning)
├── simulation/ # Entry point for execution
├── results/ # Output metrics and logs


---

## ▶️ How to Run

1. Install SUMO and ensure it's added to system PATH  
2. Install Python dependencies:
```bash
pip install -r requirements.txt

3. Run simulation:

python simulation/run_simulation.py


Results
Compared baseline (fixed signal timing) vs Q-Learning based adaptive system
Achieved approximately:

✅ ~60% reduction in average vehicle waiting time



🚀 Future Improvements
Upgrade Q-Learning → Deep Q Network (DQN)
Extend to multi-junction coordination
Incorporate real-time traffic data
Add dashboard for visualization and monitoring
👨‍💻 Author

Aditya
AI Leadership Program – IIM Lucknow
