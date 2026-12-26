#include "RDWorldSubsystem.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

namespace
{
	FString ResolveProjectPath(const FString& ProjectRelativePath)
	{
		if (FPaths::IsRelative(ProjectRelativePath))
		{
			return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / ProjectRelativePath);
		}
		return ProjectRelativePath;
	}

	bool TryGetVec2(const TSharedPtr<FJsonValue>& Value, FVector2D& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* XY = nullptr;
		if (!Value || !Value->TryGetArray(XY) || !XY || XY->Num() < 2) return false;
		double X = 0, Y = 0;
		(*XY)[0]->TryGetNumber(X);
		(*XY)[1]->TryGetNumber(Y);
		Out = FVector2D((float)X, (float)Y);
		return true;
	}

	bool TryGetObject(const TSharedPtr<FJsonValue>& Value, TSharedPtr<FJsonObject>& Out)
	{
		const TSharedPtr<FJsonObject>* Obj = nullptr;
		if (!Value || !Value->TryGetObject(Obj) || !Obj || !*Obj) return false;
		Out = *Obj;
		return true;
	}

	bool DeserializeArray(const FString& JsonText, TArray<TSharedPtr<FJsonValue>>& OutRoot)
	{
		TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
		return FJsonSerializer::Deserialize(Reader, OutRoot);
	}
}

FVector URDWorldSubsystem::GeoToWorld(float EastM, float NorthM, float ElevM) const
{
	return FVector(EastM * 100.f, NorthM * 100.f, ElevM * 100.f);
}

FVector2D URDWorldSubsystem::WorldToGeo(const FVector& WorldLocation) const
{
	return FVector2D(WorldLocation.X * 0.01f, WorldLocation.Y * 0.01f);
}

bool URDWorldSubsystem::ReadTextFile(const FString& AbsolutePath, FString& OutText) const
{
	if (!FFileHelper::LoadFileToString(OutText, *AbsolutePath))
	{
		UE_LOG(LogTemp, Warning, TEXT("[RealDenver] Missing geo file: %s (run the editor geo importer to decompress .json.gz)"), *AbsolutePath);
		return false;
	}
	return true;
}

bool URDWorldSubsystem::ParseBuildings(const FString& JsonText)
{
	TArray<TSharedPtr<FJsonValue>> Root;
	if (!DeserializeArray(JsonText, Root)) return false;

	Buildings.Reset();
	for (const TSharedPtr<FJsonValue>& Entry : Root)
	{
		TSharedPtr<FJsonObject> Obj;
		if (!TryGetObject(Entry, Obj)) continue;
		FRDBuildingRecord B;
		double Num = 0;
		if (Obj->TryGetNumberField(TEXT("id"), Num)) B.Id = (int32)Num;
		if (Obj->TryGetNumberField(TEXT("height_m"), Num)) B.HeightM = (float)Num;
		if (Obj->TryGetNumberField(TEXT("base_m"), Num)) B.BaseM = (float)Num;
		Obj->TryGetStringField(TEXT("type"), B.Type);
		const TArray<TSharedPtr<FJsonValue>>* Ring = nullptr;
		if (Obj->TryGetArrayField(TEXT("ring"), Ring) && Ring)
		{
			for (const TSharedPtr<FJsonValue>& P : *Ring)
			{
				FVector2D Pt;
				if (TryGetVec2(P, Pt)) B.Ring.Add(Pt);
			}
		}
		if (B.Ring.Num() >= 3) Buildings.Add(MoveTemp(B));
	}
	UE_LOG(LogTemp, Log, TEXT("[RealDenver] Loaded %d buildings"), Buildings.Num());
	return Buildings.Num() > 0;
}

bool URDWorldSubsystem::ParseRoads(const FString& JsonText)
{
	TArray<TSharedPtr<FJsonValue>> Root;
	if (!DeserializeArray(JsonText, Root)) return false;

	Roads.Reset();
	for (const TSharedPtr<FJsonValue>& Entry : Root)
	{
		TSharedPtr<FJsonObject> Obj;
		if (!TryGetObject(Entry, Obj)) continue;
		FRDRoadRecord R;
		double Num = 0;
		if (Obj->TryGetNumberField(TEXT("id"), Num)) R.Id = (int64)Num;
		if (Obj->TryGetNumberField(TEXT("speed"), Num)) R.SpeedMph = (float)Num;
		if (Obj->TryGetNumberField(TEXT("width_m"), Num)) R.WidthM = (float)Num;
		Obj->TryGetBoolField(TEXT("oneway"), R.bOneWay);
		Obj->TryGetBoolField(TEXT("median"), R.bMedian);
		Obj->TryGetStringField(TEXT("name"), R.Name);
		Obj->TryGetStringField(TEXT("funclass"), R.FunctionalClass);
		const TArray<TSharedPtr<FJsonValue>>* Pts = nullptr;
		if (Obj->TryGetArrayField(TEXT("pts"), Pts) && Pts)
		{
			for (const TSharedPtr<FJsonValue>& P : *Pts)
			{
				FVector2D Pt;
				if (TryGetVec2(P, Pt)) R.Points.Add(Pt);
			}
		}
		if (R.Points.Num() >= 2) Roads.Add(MoveTemp(R));
	}
	UE_LOG(LogTemp, Log, TEXT("[RealDenver] Loaded %d roads"), Roads.Num());
	bRoadsLoaded = Roads.Num() > 0;
	return bRoadsLoaded;
}

bool URDWorldSubsystem::LoadGeoDirectory(const FString& ProjectRelativeDir)
{
	const FString Dir = ResolveProjectPath(ProjectRelativeDir);
	bool bOk = false;
	FString Text;
	if (ReadTextFile(Dir / TEXT("roads.json"), Text)) bOk = ParseRoads(Text);
	if (ReadTextFile(Dir / TEXT("buildings.json"), Text)) ParseBuildings(Text);
	// Full-resolution lidar terrain for 4.4 km x 3.3 km; downtown tile loads faster.
	LoadTerrain(ProjectRelativeDir / TEXT("terrain_2m.raw"), ProjectRelativeDir / TEXT("terrain_2m.json"));
	return bOk;
}

bool URDWorldSubsystem::LoadTerrain(const FString& RawPath, const FString& MetaPath)
{
	FString MetaText;
	if (!ReadTextFile(ResolveProjectPath(MetaPath), MetaText)) return false;

	TSharedPtr<FJsonObject> Meta;
	TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(MetaText);
	if (!FJsonSerializer::Deserialize(Reader, Meta) || !Meta) return false;

	double Num = 0;
	if (Meta->TryGetNumberField(TEXT("nx"), Num)) TerrainMeta.Nx = (int32)Num;
	if (Meta->TryGetNumberField(TEXT("ny"), Num)) TerrainMeta.Ny = (int32)Num;
	if (Meta->TryGetNumberField(TEXT("cell_m"), Num)) TerrainMeta.CellM = (float)Num;
	if (Meta->TryGetNumberField(TEXT("zmin_m"), Num)) TerrainMeta.ZMinM = (float)Num;
	if (Meta->TryGetNumberField(TEXT("e_min"), Num)) TerrainMeta.EMin = (float)Num;
	if (Meta->TryGetNumberField(TEXT("e_max"), Num)) TerrainMeta.EMax = (float)Num;
	if (Meta->TryGetNumberField(TEXT("n_min"), Num)) TerrainMeta.NMin = (float)Num;
	if (Meta->TryGetNumberField(TEXT("n_max"), Num)) TerrainMeta.NMax = (float)Num;
	// Trust extents over the stored cell size (guards against mislabeled cell_m).
	if (TerrainMeta.EMax > TerrainMeta.EMin && TerrainMeta.Nx > 0)
	{
		TerrainMeta.CellM = (TerrainMeta.EMax - TerrainMeta.EMin) / TerrainMeta.Nx;
	}

	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *ResolveProjectPath(RawPath))) return false;
	const int32 Count = (int32)Bytes.Num() / 2;
	TerrainRaw.SetNumUninitialized(Count);
	if (Count > 0)
	{
		FMemory::Memcpy(TerrainRaw.GetData(), Bytes.GetData(), Bytes.Num());
	}
	bTerrainLoaded = TerrainRaw.Num() == TerrainMeta.Nx * TerrainMeta.Ny && TerrainRaw.Num() > 0;
	UE_LOG(LogTemp, Log, TEXT("[RealDenver] Terrain loaded: %dx%d (%s)"), TerrainMeta.Nx, TerrainMeta.Ny, bTerrainLoaded ? TEXT("ok") : TEXT("SIZE MISMATCH"));
	return bTerrainLoaded;
}

float URDWorldSubsystem::SampleRawBilinear(float EastM, float NorthM) const
{
	const float Fx = (EastM - TerrainMeta.EMin) / TerrainMeta.CellM;
	const float Fy = (NorthM - TerrainMeta.NMin) / TerrainMeta.CellM;
	const int32 X0 = FMath::Clamp(FMath::FloorToInt(Fx), 0, TerrainMeta.Nx - 2);
	const int32 Y0 = FMath::Clamp(FMath::FloorToInt(Fy), 0, TerrainMeta.Ny - 2);
	const float Tx = FMath::Clamp(Fx - X0, 0.f, 1.f);
	const float Ty = FMath::Clamp(Fy - Y0, 0.f, 1.f);
	auto At = [&](int32 X, int32 Y) -> float { return (float)TerrainRaw[Y * TerrainMeta.Nx + X]; };
	const float A = FMath::Lerp(At(X0, Y0), At(X0 + 1, Y0), Tx);
	const float B = FMath::Lerp(At(X0, Y0 + 1), At(X0 + 1, Y0 + 1), Tx);
	return FMath::Lerp(A, B, Ty);
}

bool URDWorldSubsystem::SampleElevationM(float EastM, float NorthM, float& OutElevM) const
{
	if (!bTerrainLoaded) return false;
	const float Emax = TerrainMeta.EMin + TerrainMeta.Nx * TerrainMeta.CellM;
	const float Nmax = TerrainMeta.NMin + TerrainMeta.Ny * TerrainMeta.CellM;
	if (EastM < TerrainMeta.EMin || EastM > Emax || NorthM < TerrainMeta.NMin || NorthM > Nmax) return false;
	OutElevM = TerrainMeta.ZMinM + SampleRawBilinear(EastM, NorthM) * 0.01f;
	return true;
}

bool URDWorldSubsystem::GetRandomRoadPoint(const FVector2D& CenterGeoM, float RadiusM, FVector& OutWorldLocation, float& OutSpeedMph) const
{
	if (Roads.Num() == 0) return false;
	for (int32 Attempt = 0; Attempt < 32; ++Attempt)
	{
		const FRDRoadRecord& R = Roads[FMath::RandHelper(Roads.Num())];
		const FVector2D& P = R.Points[FMath::RandHelper(R.Points.Num())];
		if (FVector2D::Distance(P, CenterGeoM) > RadiusM) continue;
		float Elev = TerrainMeta.ZMinM;
		SampleElevationM(P.X, P.Y, Elev);
		OutWorldLocation = GeoToWorld(P.X, P.Y, Elev + 1.f);
		OutSpeedMph = R.SpeedMph;
		return true;
	}
	return false;
}

bool URDWorldSubsystem::GetNearestRoadPoint(const FVector& WorldLocation, FVector& OutWorldLocation, float& OutDistanceCm) const
{
	const FVector2D Geo = WorldToGeo(WorldLocation);
	float BestSq = TNumericLimits<float>::Max();
	bool bFound = false;
	for (const FRDRoadRecord& R : Roads)
	{
		for (int32 i = 0; i + 1 < R.Points.Num(); ++i)
		{
			const FVector2D A = R.Points[i];
			const FVector2D B = R.Points[i + 1];
			const float t = FMath::Clamp(FVector2D::DotProduct(Geo - A, B - A) / FMath::Max(1.f, FVector2D::DistSquared(A, B)), 0.f, 1.f);
			const FVector2D Closest = FMath::Lerp(A, B, t);
			const float Dsq = FVector2D::DistSquared(Closest, Geo);
			if (Dsq < BestSq)
			{
				BestSq = Dsq;
				float Elev = TerrainMeta.ZMinM + 60.f;
				SampleElevationM(Closest.X, Closest.Y, Elev);
				OutWorldLocation = GeoToWorld(Closest.X, Closest.Y, Elev + 1.f);
				bFound = true;
			}
		}
	}
	OutDistanceCm = FMath::Sqrt(BestSq) * 100.f;
	return bFound;
}
