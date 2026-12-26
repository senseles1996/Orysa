#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "OrysaLobbySubsystem.generated.h"

class ASkeletalMeshActor;
class ACameraActor;
class APlayerController;

UCLASS()
class ORYSALOBBY_API UOrysaLobbySubsystem final : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual TStatId GetStatId() const override;

private:
    TWeakObjectPtr<ASkeletalMeshActor> Model;
    TWeakObjectPtr<ACameraActor> View;
    TWeakObjectPtr<APlayerController> OwnerPC;
    FVector Centre = FVector::ZeroVector;
    float Height = 175.f;
    float TargetYaw = 0.f;
    float Yaw = 0.f;
    float Magnification = 1.f;
    float OriginX = 0.f;
    float OriginY = 0.f;
    float PrevX = 0.f;
    int32 Shot = 0;
    bool bPressed = false;
    bool bDragged = false;
};
