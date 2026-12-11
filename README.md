<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" width="100%" alt="Three robots map a building whose walls spell Bhavarth Kokane, and find a person waving for help">
</picture>

### Hi, I'm Bhavarth. I build robots.

Lately that means a drone that finds people who need help, a team of robots that searches collapsed buildings, and a robotic arm that learned to pick things up. I mostly write C++ and Python, with ROS 2.

<table>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/Autonomous_swarm_bots"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/swarm-dark.svg"><img src="assets/swarm-light.svg" width="100%" alt="A wheel-leg robot rolling over debris while its body stays level"></picture></a>
<br>
<b><a href="https://github.com/Bhavarth257/Autonomous_swarm_bots">Rescue swarm</a></b>
<br>
Three wheel-leg robots search a collapsed building with no central controller. If one tips over, the others take its rooms. In three hard simulated buildings they found 4 or 5 of the 6 victims each time, with no false positives.
<br><br>
<sub>ROS 2 · Gazebo · Nav2 · YOLOv8 · C++</sub>
</td>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/Autonomous-drone-surveillance-system"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/drone-dark.svg"><img src="assets/drone-light.svg" width="100%" alt="A drone flying around buildings to a person and circling them"></picture></a>
<br>
<b><a href="https://github.com/Bhavarth257/Autonomous-drone-surveillance-system">Search-and-rescue drone</a></b>
<br>
Someone shares their GPS position. The drone flies to them around buildings, picks them out by camera and stays with them. Across three full simulated missions it never followed the wrong person.
<br><br>
<sub>PX4 · ROS 2 · Gazebo · YOLO · C++</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/Robotic-arm"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/arm-dark.svg"><img src="assets/arm-light.svg" width="100%" alt="A robotic arm picking up a cube and placing it on a target"></picture></a>
<br>
<b><a href="https://github.com/Bhavarth257/Robotic-arm">Robotic arm</a></b>
<br>
An SO-101 arm that learned to pick and place a cube with PPO. It succeeds 96% of the time in simulation, or 86% with randomised physics and delays. The real arm now moves through MoveIt. Next up: two arms handing objects to each other.
<br><br>
<sub>PyTorch · ManiSkill · MoveIt · ROS 2</sub>
</td>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/gnss-sentinel"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/gnss-dark.svg"><img src="assets/gnss-light.svg" width="100%" alt="Raw GPS drifting off a trail while the trusted estimate stays on it"></picture></a>
<br>
<b><a href="https://github.com/Bhavarth257/gnss-sentinel">GNSS Sentinel</a></b>
<br>
Scores how much a rover should trust its GPS, from 0 to 1, and leans on wheels and IMU when the fix goes bad. In simulation its error is 0.7 to 1.2 m, against 2.3 m for raw GPS. <a href="https://bhavarth257.github.io/gnss-sentinel/">Try it in your browser</a>.
<br><br>
<sub>JavaScript · three.js</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/haybales_ecommerce"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/parali-dark.svg"><img src="assets/parali-light.svg" width="100%" alt="A truck carrying straw bales from a field to a plant"></picture></a>
<br>
<b><a href="https://github.com/Bhavarth257/haybales_ecommerce">Parali Setu</a></b>
<br>
A marketplace where farmers sell crop stubble instead of burning it, and transporters pick up the haul. Works in seven languages and on cheap phones. Built for the AWS Bharat Builds hackathon.
<br><br>
<sub>TypeScript · Next.js · AWS CDK · DynamoDB · Bedrock</sub>
</td>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/movie_agent"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/seats-dark.svg"><img src="assets/seats-light.svg" width="100%" alt="A seat map where every block of three seats is checked and the best one picked"></picture></a>
<br>
<b><a href="https://github.com/Bhavarth257/movie_agent">movie_agent</a></b>
<br>
Tell it a film and it will find a show and hold the best seats. The show parser, matcher and seat picker are done. Booking and the Telegram side come next.
<br><br>
<sub>Python · SQLite · Claude</sub>
</td>
</tr>
</table>

<sub>The banner is a small simulation. Each robot casts lidar rays into a grid, and a cell appears when the first ray reaches it. The code is in <a href="scripts/banner.py">scripts/banner.py</a>.</sub>
