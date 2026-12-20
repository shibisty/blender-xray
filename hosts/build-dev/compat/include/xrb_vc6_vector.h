// VC6 std::vector semantics for the X-Ray 1.0 development builds.
//
// The 2002-2003 sources were written against the Visual C++ 6 STL, where vector<T>::iterator is a
// plain T*: the code returns begin() as Fvector*, memcpy()s into it, compares it with pointers and
// so on. The current STL has class iterators, so this header supplies a vector with the VC6
// interface whose iterators are pointers again; storage and growth are delegated to std::vector.
// xrb_dev_compat.h maps the token `vector` to it after the real STL headers are parsed.
// Compile-only compatibility: the engine code is unchanged and behaves as it did with VC6.
#pragma once
#include <vector>
#include <iterator>
#include <algorithm>

namespace std {

template <class T, class A = allocator<T> >
class xrb_vec
{
	std::vector<T, A> v;
	typedef std::vector<T, A> base;
public:
	typedef T                                   value_type;
	typedef A                                   allocator_type;
	typedef T*                                  iterator;
	typedef const T*                            const_iterator;
	typedef T&                                  reference;
	typedef const T&                            const_reference;
	typedef T*                                  pointer;
	typedef const T*                            const_pointer;
	typedef size_t                              size_type;
	typedef ptrdiff_t                           difference_type;
	typedef std::reverse_iterator<iterator>       reverse_iterator;
	typedef std::reverse_iterator<const_iterator> const_reverse_iterator;

	xrb_vec() {}
	explicit xrb_vec(size_type n) : v(n) {}
	xrb_vec(size_type n, const T& x) : v(n, x) {}
	xrb_vec(int n, const T& x) : v((size_type)n, x) {}
	template <class It> xrb_vec(It f, It l) : v(f, l) {}
	xrb_vec(const xrb_vec& o) : v(o.v) {}
	xrb_vec& operator=(const xrb_vec& o) { v = o.v; return *this; }

	iterator       begin()       { return v.empty() ? 0 : v.data(); }
	const_iterator begin() const { return v.empty() ? 0 : v.data(); }
	iterator       end()         { return begin() + v.size(); }
	const_iterator end() const   { return begin() + v.size(); }
	reverse_iterator       rbegin()       { return reverse_iterator(end()); }
	const_reverse_iterator rbegin() const { return const_reverse_iterator(end()); }
	reverse_iterator       rend()         { return reverse_iterator(begin()); }
	const_reverse_iterator rend() const   { return const_reverse_iterator(begin()); }

	size_type size() const      { return v.size(); }
	size_type max_size() const  { return v.max_size(); }
	size_type capacity() const  { return v.capacity(); }
	bool      empty() const     { return v.empty(); }
	void      reserve(size_type n) { v.reserve(n); }
	void      resize(size_type n)  { v.resize(n); }
	void      resize(size_type n, const T& x) { v.resize(n, x); }
	void      clear()           { v.clear(); }

	reference       operator[](size_type i)       { return v[i]; }
	const_reference operator[](size_type i) const { return v[i]; }
	reference       at(size_type i)       { return v.at(i); }
	const_reference at(size_type i) const { return v.at(i); }
	reference       front()       { return v.front(); }
	const_reference front() const { return v.front(); }
	reference       back()        { return v.back(); }
	const_reference back() const  { return v.back(); }

	void push_back(const T& x) { v.push_back(x); }
	void pop_back()            { v.pop_back(); }

	void assign(size_type n, const T& x) { v.assign(n, x); }
	template <class It> void assign(It f, It l) { v.assign(f, l); }

	iterator insert(iterator p, const T& x)
	{ size_type i = p - begin(); v.insert(v.begin() + i, x); return begin() + i; }
	iterator insert(iterator p) { return insert(p, T()); }
	void insert(iterator p, size_type n, const T& x)
	{ size_type i = p - begin(); v.insert(v.begin() + i, n, x); }
	void insert(iterator p, int n, const T& x) { insert(p, (size_type)n, x); }
	template <class It> void insert(iterator p, It f, It l)
	{ size_type i = p - begin(); v.insert(v.begin() + i, f, l); }

	iterator erase(iterator p)
	{ size_type i = p - begin(); v.erase(v.begin() + i); return begin() + i; }
	iterator erase(iterator f, iterator l)
	{ size_type i = f - begin(), j = l - begin(); v.erase(v.begin() + i, v.begin() + j); return begin() + i; }

	void swap(xrb_vec& o) { v.swap(o.v); }
	allocator_type get_allocator() const { return v.get_allocator(); }

	friend bool operator==(const xrb_vec& a, const xrb_vec& b) { return a.v == b.v; }
	friend bool operator!=(const xrb_vec& a, const xrb_vec& b) { return a.v != b.v; }
	friend bool operator< (const xrb_vec& a, const xrb_vec& b) { return a.v <  b.v; }
};

// vector<bool> had no pointer iterators in VC6 either
template <class A>
class xrb_vec<bool, A> : public std::vector<bool, A>
{
	typedef std::vector<bool, A> base;
public:
	xrb_vec() {}
	explicit xrb_vec(size_t n) : base(n) {}
	xrb_vec(size_t n, bool x) : base(n, x) {}
};

template <class T, class A> inline void swap(xrb_vec<T, A>& a, xrb_vec<T, A>& b) { a.swap(b); }

} // namespace std
