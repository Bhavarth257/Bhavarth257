<img src="assets/banner.svg" width="100%" alt="Bhavarth Kokane">

Hi, I'm Bhavarth. I build robots, mostly in simulation, and more recently one real arm. ROS 2, C++, Python, PX4, Gazebo, PyTorch.

### [Search-and-rescue drone](https://github.com/Bhavarth257/Autonomous-drone-surveillance-system)

Someone who needs help shares their GPS. The drone flies over, works out which person it is and stays with them.

GPS is too rough to tell two people apart when they're close together, so the drone watches how each person moves and compares that with how the GPS moves. It hasn't flown on real hardware yet.

<img src="images/drone-dashboard.png" width="100%" alt="Drone dashboard with a city map, the drone's camera locked on a walking person, and telemetry">

### [Rescue swarm](https://github.com/Bhavarth257/Autonomous_swarm_bots)

Three robots split up a collapsed building and look for people. No central computer tells them what to do, and if one tips over the others take its rooms.

This is the fifth robot design. An early one kept doing backflips. On the hard maps they find 4 or 5 of the 6 victims, and everything that went wrong on the way is in [ISSUES_FACED.md](https://github.com/Bhavarth257/Autonomous_swarm_bots/blob/main/ISSUES_FACED.md).

<img src="images/swarm-robot.jpg" width="42%" alt="The red wheel-leg robot in the simulator"> <img src="images/swarm-dashboard.png" width="56%" alt="Mission control with the map three robots made of the building">

### [Robotic arm](https://github.com/Bhavarth257/Robotic-arm)

An SO-101 arm that learned to pick up a cube and put it down somewhere else. In simulation it works 96% of the time, or 86% once I randomise the physics and add delays. The real one moves through MoveIt. Next I want two arms handing things to each other.

### [GNSS Sentinel](https://github.com/Bhavarth257/gnss-sentinel)

Small robots tend to believe whatever their GPS says. This one scores how much to trust it, and falls back on its wheels and IMU when the GPS jumps or drifts.

It [runs in your browser](https://bhavarth257.github.io/gnss-sentinel/). Press 2 to make the GPS drift and watch what the rover does.

<img src="images/gnss-sentinel.jpg" width="100%" alt="The rover on a trail with its GPS trust at 0.98">

### [Parali Setu](https://github.com/Bhavarth257/haybales_ecommerce)

Farmers in Punjab and Haryana burn their leftover straw because clearing the field costs money. This is a site where they can sell it instead. Made for the AWS Bharat Builds hackathon.

<img src="images/parali-setu.jpg" width="100%" alt="Parali Setu home page: Don't burn your stubble. Sell it.">

### [movie_agent](https://github.com/Bhavarth257/movie_agent)

Not finished. You tell it a film and it finds a show and good seats. It can read the listings, match shows and pick seats, but it can't book anything yet.
