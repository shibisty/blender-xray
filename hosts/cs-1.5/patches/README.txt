Правки совместимости дерева ЧН 1.5 (git apply по порядку имён, после сброса подмодуля).
0001 — luabind: std::terminate; BugTrap: размещающий new (MSVC 14.5x).
0002 — xrCore: xr_delete(T* const&).
0003 — xrCore: объявление _set_new_handler.
0004 — рендеры: определение std::terminate в ResourceManager_Scripting.
0005 — luabind: get_class_rep<class T>.
0006 — xrCore: _quaternion без XRCORE_API.
0007 — рендеры: light::export -> _export.
