// xrb_iob.cpp: added to xrEngine by xrb.override.props (the project file is not changed).
// oalibmt.lib (OpenAutomate SDK) was built against the old VS2008 CRT and imports __iob_func,
// which UCRT (VS2015+) no longer has: LNK2001 __imp____iob_func.
// OpenAutomate only runs with the -openautomate switch; the host never uses it. Here the import gets
// three zeroed old-style FILE structures (32 bytes each, the VS2008 layout) so the link succeeds.
namespace
{
    struct old_crt_file { char* ptr; int cnt; char* base; int flag; int file; int charbuf; int bufsiz; char* tmpfname; };
    old_crt_file g_old_iob[3];
}

extern "C" void* __cdecl xrb_old_iob_func(void) { return g_old_iob; }

// x86: the C variable _imp____iob_func gets the symbol __imp____iob_func (pointer to the imported function)
extern "C" void* _imp____iob_func = (void*)&xrb_old_iob_func;
