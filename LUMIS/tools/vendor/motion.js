// GSAP 3 (free, all plugins) and Lenis, bundled once for the site.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { Draggable } from 'gsap/Draggable';
import { InertiaPlugin } from 'gsap/InertiaPlugin';
import { SplitText } from 'gsap/SplitText';
import { Flip } from 'gsap/Flip';
import Lenis from 'lenis';
gsap.registerPlugin(ScrollTrigger, Draggable, InertiaPlugin, SplitText, Flip);
export { gsap, ScrollTrigger, Draggable, InertiaPlugin, SplitText, Flip, Lenis };
