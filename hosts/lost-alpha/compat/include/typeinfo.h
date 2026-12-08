// typeinfo.h: старый заголовок MSVC (до VS2015), в новом STL его нет. Совместимость для xrCore.h.
#pragma once
#include <typeinfo>
using std::bad_cast;
using std::bad_typeid;
