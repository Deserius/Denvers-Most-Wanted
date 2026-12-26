#include "RDDrivableVehicle.h"
#include "RDVehicleLibrary.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "ChaosVehicleWheel.h"
#include "SkeletalMeshTypes.h"
#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"

ARDDrivableVehicle::ARDDrivableVehicle()
{
	// AWheeledVehiclePawn already creates Mesh + VehicleMovementComponent.
	bReplicates = true;
	SetReplicatingMovement(true);
}

UChaosWheeledVehicleMovementComponent* ARDDrivableVehicle::GetWheeledMovement() const
{
	return Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
}

void ARDDrivableVehicle::ApplySpec(const FRDVehicleSpec& Spec)
{
	if (UChaosWheeledVehicleMovementComponent* MC = GetWheeledMovement())
	{
		MC->WheelSetups.Empty();
		for (const FRDWheelSpec& W : Spec.Wheels)
		{
			FChaosWheelSetup Setup;
			Setup.BoneName = W.BoneName;
			Setup.AdditionalOffset = W.AdditionalOffset;
			if (UClass* WC = W.WheelClass.LoadSynchronous(LOAD_None))
			{
				Setup.WheelClass = WC;
			}
			MC->WheelSetups.Add(Setup);
		}

		MC->EngineSetup.MaxTorque = Spec.EngineMaxTorque;
		MC->EngineSetup.MaxRPM = Spec.EngineMaxRPM;
		MC->TransmissionSetup.FinalRatio = Spec.FinalDriveRatio;
		MC->SteeringSetup.AngleRatio = Spec.SteerAngleDeg;
		// Vehicle mass is defined by the skeletal mesh physics asset; MassKg can be
		// applied to the body instance once the mesh is set (see Python import step).
	}

	if (USkeletalMesh* SM = Spec.Mesh.LoadSynchronous())
	{
		GetMesh()->SetSkeletalMesh(SM);
	}
}

void ARDDrivableVehicle::ApplySpecFromLibrary()
{
	if (URDVehicleLibrary* Lib = Library.LoadSynchronous())
	{
		if (const FRDVehicleSpec* Spec = Lib->FindSpec(VehicleSpecId))
		{
			ApplySpec(*Spec);
		}
	}
}

void ARDDrivableVehicle::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	ApplySpecFromLibrary();
}

void ARDDrivableVehicle::BeginPlay()
{
	Super::BeginPlay();
	ApplySpecFromLibrary();
}
