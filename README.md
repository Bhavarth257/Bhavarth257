<img src="assets/banner.svg" width="100%" alt="Three robots map a dark building in 3D and raise walls that spell Bhavarth Kokane">

<img src="assets/show.svg" width="100%" alt="Hi, I'm Bhavarth. I build robots. Written in the sky by a drone light show.">

Lately I've been working on a drone that finds people who need help, a team of robots that searches collapsed buildings, and a robotic arm that learned to pick things up. I mostly write C++ and Python, with ROS 2.

<table>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/Autonomous_swarm_bots"><img src="assets/swarm.svg" width="100%" alt="Three robots searching a collapsed building together, mapping it and finding victims"></a>
<br>
<b><a href="https://github.com/Bhavarth257/Autonomous_swarm_bots">Rescue swarm</a></b>
<br>
Three wheel-leg robots search a collapsed building with no central controller. If one tips over, the others take its rooms. In three hard simulated buildings they found 4 or 5 of the 6 victims each time, with no false positives.
<br><br>
<sub>ROS 2 · Gazebo · Nav2 · YOLOv8 · C++</sub>
</td>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/Autonomous-drone-surveillance-system"><img src="assets/drone.svg" width="100%" alt="A drone avoiding an unexpected crane, finding the right person among look-alikes and following them"></a>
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
<a href="https://github.com/Bhavarth257/Robotic-arm"><img src="assets/arm.svg" width="100%" alt="Two robotic arms passing cubes to each other in mid-air and stacking them into a tower"></a>
<br>
<b><a href="https://github.com/Bhavarth257/Robotic-arm">Robotic arm</a></b>
<br>
An SO-101 arm that learned to pick and place a cube with PPO. It succeeds 96% of the time in simulation, or 86% with randomised physics and delays. The real arm now moves through MoveIt. Next up: two arms handing objects to each other, as in the animation.
<br><br>
<sub>PyTorch · ManiSkill · MoveIt · ROS 2</sub>
</td>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/gnss-sentinel"><img src="assets/gnss.svg" width="100%" alt="A rover driving a lap through hills and a town, steering by wheels and IMU whenever GPS jumps or drifts"></a>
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
<a href="https://github.com/Bhavarth257/haybales_ecommerce"><img src="assets/parali.svg" width="100%" alt="Farmers selling straw through offers while trucks clear the fields before sowing, and one unlisted field burning"></a>
<br>
<b><a href="https://github.com/Bhavarth257/haybales_ecommerce">Parali Setu</a></b>
<br>
A marketplace where farmers sell crop stubble instead of burning it, and transporters pick up the haul. Works in seven languages and on cheap phones. Built for the AWS Bharat Builds hackathon.
<br><br>
<sub>TypeScript · Next.js · AWS CDK · DynamoDB · Bedrock</sub>
</td>
<td width="50%" valign="top">
<a href="https://github.com/Bhavarth257/movie_agent"><img src="assets/seats.svg" width="100%" alt="A request matched to the right show, with every block of seats ranked in 3D and the best one picked"></a>
<br>
<b><a href="https://github.com/Bhavarth257/movie_agent">movie_agent</a></b>
<br>
Tell it a film and it will find a show and hold the best seats. The show parser, matcher and seat picker are done. Booking and the Telegram side come next.
<br><br>
<sub>Python · SQLite · Claude</sub>
</td>
</tr>
</table>

<sub>Everything above is drawn by Python scripts, and every project scene is a small simulation: <a href="scripts/swarm.py">swarm.py</a>, <a href="scripts/drone.py">drone.py</a>, <a href="scripts/arm.py">arm.py</a>, <a href="scripts/gnss.py">gnss.py</a>, <a href="scripts/parali.py">parali.py</a> and <a href="scripts/seats.py">seats.py</a>. The banner is in <a href="scripts/banner.py">banner.py</a> and the drone show in <a href="scripts/show.py">show.py</a>.</sub>
