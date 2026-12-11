"""Draws all six project scenes into assets/.

    python scripts/scenes.py
"""

from arm import arm
from drone import drone
from gnss import gnss
from parali import parali
from seats import seats
from swarm import swarm

if __name__ == "__main__":
    for scene in (swarm, drone, arm, gnss, parali, seats):
        scene()
