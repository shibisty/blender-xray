// Ogg Vorbis for xrSound.dll, which reads .ogg since November 2003. The museum shows the renderer: a sound is opened, has
// the format of its header and lasts a second, but is silent. This keeps libogg and libvorbis out of the build.
#pragma once

struct vorbis_info			{ int version; int channels; long rate; };

struct vorbis_comment		{ char** user_comments; int* comment_lengths; int comments; char* vendor; };
