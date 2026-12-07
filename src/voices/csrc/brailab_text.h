/* brailab_text.h -- text made ready for the emulated BraiLab PC (brailab_text.c).  MIT. */
#ifndef BRAILAB_TEXT_H
#define BRAILAB_TEXT_H

#ifdef __cplusplus
extern "C" {
#endif

#if defined(_WIN32)
#define BRAILAB_TEXT_API __declspec(dllexport)
#else
#define BRAILAB_TEXT_API __attribute__((visibility("default")))
#endif

/* UTF-8 to CWI-2, in place (it never grows); returns the length in bytes.  A character CWI-2 hasn't got, or a
 * broken sequence, becomes BRAILAB_VOICE_UNKNOWN (brailab_voice.h), one per character. */
BRAILAB_TEXT_API int brailab_to_cwi2(char *s);

#ifdef __cplusplus
}
#endif
#endif
