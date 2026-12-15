// afxres.h без MFC: ресурсам (.rc) дерева нужны только определения Win32 из winres.h.
// build.ps1 кладёт этот файл рядом с .rc, если в Visual Studio не установлен компонент MFC.
#pragma once
#include <winres.h>
#ifndef IDC_STATIC
#define IDC_STATIC (-1)
#endif
