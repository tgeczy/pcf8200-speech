/* bla_map.h -- Android's request on top of the app's sliders (bla_map.c).  MIT. */
#ifndef BLA_MAP_H
#define BLA_MAP_H

/* The app's rate slider (0-100) with the framework's speech rate on top (percent, 100 = normal): the slider value
 * that gives that speed, held to 0-100.  Twice the rate is half the time for each sound. */
int bla_rate(int slider, int request_percent);
/* The same for the pitch: twice the request is an octave up, held to the slider's octave. */
int bla_pitch(int slider, int request_percent);

#endif
