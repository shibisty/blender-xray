// blender-xray museum (hosts/xray-2.0): link-level stand-in for the SpeedTree 5.2 SDK libraries
// (SpeedTreeCore/SpeedTreeForest_v5.2_VC80MTDLL64_Static.lib). The SDK is licensed middleware and its
// libraries are not part of the leaked tree, only its headers. This file defines exactly the SDK symbols
// the engine references, with "no trees" behaviour: LoadTree fails (the tree gets no geometry), a forest
// has no instances. Everything else of the renderer is unaffected.
#define SPEEDTREE_ALLOCATORS_DECLARED
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <speedtree/core/core.h>
#include <speedtree/core/memory.h>
#include <speedtree/core/coordsys.h>
#include <speedtree/core/wind.h>
#include <speedtree/forest/forest.h>
#include <speedtree/forest/grass.h>

namespace SpeedTree {

// --- allocator ---------------------------------------------------------------------------------
CAllocatorInterface::CAllocatorInterface( CAllocator* pAllocator )		{ g_pAllocator = pAllocator; }

// --- coordinate system -------------------------------------------------------------------------
static CDefaultCoordinateSystem	s_rhcs_zup;
static CRHCS_Yup				s_rhcs_yup;
static CLHCS_Yup				s_lhcs_yup;
static CLHCS_Zup				s_lhcs_zup;

const Vec3 CDefaultCoordinateSystem::m_vOut		= Vec3( 0.0f, 1.0f, 0.0f );
const Vec3 CDefaultCoordinateSystem::m_vRight	= Vec3( 1.0f, 0.0f, 0.0f );
const Vec3 CDefaultCoordinateSystem::m_vUp		= Vec3( 0.0f, 0.0f, 1.0f );

const CCoordSysBase*		CCoordSys::m_pCoordSys		= &s_rhcs_zup;
CCoordSys::ECoordSysType	CCoordSys::m_eCoordSysType	= CCoordSys::COORD_SYS_RIGHT_HANDED_Z_UP;

void CCoordSys::SetCoordSys( ECoordSysType eType, const CCoordSysBase* pCustomConverter )
{
	m_eCoordSysType = eType;
	switch ( eType ) {
	case COORD_SYS_RIGHT_HANDED_Y_UP:	m_pCoordSys = &s_rhcs_yup; break;
	case COORD_SYS_LEFT_HANDED_Z_UP:	m_pCoordSys = &s_lhcs_zup; break;
	case COORD_SYS_LEFT_HANDED_Y_UP:	m_pCoordSys = &s_lhcs_yup; break;
	case COORD_SYS_CUSTOM:				m_pCoordSys = pCustomConverter ? pCustomConverter : &s_rhcs_zup; break;
	default:							m_pCoordSys = &s_rhcs_zup; break;
	}
}

st_bool		CCoordSys::IsLeftHanded( void )									{ return m_pCoordSys->IsLeftHanded( ); }
st_bool		CCoordSys::IsYAxisUp( void )									{ return m_pCoordSys->IsYAxisUp( ); }
Vec3		CCoordSys::ConvertFromStd( st_float32 x, st_float32 y, st_float32 z )	{ return m_pCoordSys->ConvertFromStd( x, y, z ); }
const Vec3&	CCoordSys::UpAxis( void )										{ return m_pCoordSys->UpAxis( ); }

// --- wind --------------------------------------------------------------------------------------
CWind::SParams::SParams( )												{ memset( this, 0, sizeof( *this ) ); }
CWind::CWind( )															{ }
CWind::~CWind( )														{ }
void CWind::SetStrength( st_float32 )									{ }
void CWind::SetDirection( const st_float32[3] )							{ }
void CWind::Advance( bool, st_float32 )									{ }
void CWind::SetWindLeader( const CWind* )								{ }

// --- core (tree) -------------------------------------------------------------------------------
static char s_error[512];
static bool s_has_error;

void CCore::SetError( const st_char* pError, ... )
{
	va_list args;
	va_start( args, pError );
	vsnprintf( s_error, sizeof( s_error ), pError, args );
	va_end( args );
	s_has_error = true;
}

const st_char* CCore::GetError( void )
{
	if ( !s_has_error )
		return NULL;
	s_has_error = false;
	return s_error;
}

st_bool CCore::IsAuthorized( void )										{ return true; }

CCore::CCore( ) :
	m_pSrtBuffer( NULL ), m_nNumCollisionObjects( 0 ), m_pCollisionObjects( NULL ),
	m_bOwnsSrtBuffer( false ), m_bBillboardTexCoordsCopied( false )
{
	memset( m_abGeometryTypesPresent, 0, sizeof( m_abGeometryTypesPresent ) );
	memset( m_pUserStrings, 0, sizeof( m_pUserStrings ) );
}

CCore::~CCore( )														{ }

st_bool CCore::LoadTree( const st_byte*, st_uint32, st_bool, st_float32 )
{
	SetError( "SpeedTree SDK is not available in this build (blender-xray stub): trees are not loaded" );
	return false;
}

CWind& CCore::GetWind( void )											{ return m_cWind; }

SVerticalBillboards::SVerticalBillboards( ) :
	m_nMaterialIndex( -1 ), m_nNumBillboards( 0 ), m_fWidth( 0.0f ), m_fTopCoord( 0.0f ), m_fBottomCoord( 0.0f ),
	m_pTexCoords( NULL )
{
}

SVerticalBillboards::~SVerticalBillboards( )							{ }

SHorizontalBillboard::SHorizontalBillboard( ) : m_bPresent( false ), m_nMaterialIndex( -1 )
{
	memset( m_afTexCoords, 0, sizeof( m_afTexCoords ) );
}

SHorizontalBillboard::~SHorizontalBillboard( )							{ }

SGeometry::SGeometry( ) :
	m_nNumMaterials( 0 ), m_pMaterials( NULL ), m_nNumBranchLods( 0 ), m_pBranchLods( NULL ),
	m_nNumFrondLods( 0 ), m_pFrondLods( NULL ), m_nNumLeafMeshLods( 0 ), m_pLeafMeshLods( NULL ),
	m_nNumLeafCardLods( 0 ), m_pLeafCardLods( NULL ), m_pCompositeIndexedLods( NULL )
{
}

SGeometry::~SGeometry( )												{ }

st_bool SIndexedTriangles::HasGeometry( void ) const					{ return false; }
st_bool SLeafCards::HasGeometry( void ) const							{ return false; }

// --- forest ------------------------------------------------------------------------------------
CInstance::CInstance( )													{ }
CInstance::~CInstance( )												{ }

CForest::CForest( )														{ }
CForest::~CForest( )													{ }
st_bool CForest::ReplaceTree( const CTree*, CTree* )					{ return true; }
CTree* CForest::AllocateTree( void ) const								{ return new CTree; }
// no trees: the render walks m_pBaseTrees after culling (speedtree_forest::get_visible_tree_components)
void CForest::CullAndComputeLOD( const CView&, SForestCullResults& sResults, st_bool )	{ sResults.m_pBaseTrees = &m_aBaseTrees; }
st_bool CForest::RegisterTree( CTree* )									{ return true; }
st_bool CForest::UnregisterTree( const CTree* )							{ return true; }
st_bool CForest::TreeIsRegistered( const CTree* ) const					{ return false; }
st_bool CForest::ChangeInstance( const CTree*, const CInstance&, const CInstance& )	{ return true; }
st_bool CForest::ClearInstances( const CTree*, st_bool )				{ return true; }
st_bool CForest::DeleteInstances( const CTree*, const CInstance*, st_int32, st_bool )	{ return true; }
st_bool CForest::GetInstances( const CTree*, TInstanceArray& ) const	{ return false; }
st_bool CForest::InitBillboardSystem( void )							{ return true; }
st_bool CForest::PopulateAtOnce( const SCompletePopulation& )			{ return true; }
st_int32 CForest::UpdateTreeCellExtents( void )							{ return 0; }
void CForest::EndInitialPopulation( void )								{ }
void CForest::GetPopulationStats( SPopulationStats& sStats )
{
	sStats.m_nNumCells = sStats.m_nNumBaseTrees = sStats.m_nNumInstances = 0;
	sStats.m_fAverageNumInstancesPerBase = 0.0f;
	sStats.m_nMaxNumBillboardsPerCell = sStats.m_nMaxNumInstancesPerCell = 0;
}

st_bool CView::Set( const Vec3&, const Mat4x4&, const Mat4x4&, st_float32, st_float32 )	{ return true; }
void CView::SetLodRefPoint( const Vec3& )								{ }

CGrass::CGrass( )														{ }
CGrass::~CGrass( )														{ }
st_bool CGrass::Init( const char*, st_int32, st_int32, st_float32 )		{ return false; }
void CGrass::Cull( const CView&, SGrassCullResults& )					{ }

} // namespace SpeedTree
