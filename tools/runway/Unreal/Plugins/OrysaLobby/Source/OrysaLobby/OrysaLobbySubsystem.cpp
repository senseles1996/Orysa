#include "OrysaLobbySubsystem.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, OrysaLobby)

TStatId UOrysaLobbySubsystem::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UOrysaLobbySubsystem, STATGROUP_Tickables);
}

void UOrysaLobbySubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || World.GetNetMode() == NM_DedicatedServer) return;
    for (TActorIterator<ASkeletalMeshActor> It(&World); It; ++It)
    {
        if (!It->ActorHasTag(TEXT("OrysaInteractive"))) continue;
        Model = *It;
        FVector Extent;
        Model->GetActorBounds(false, Centre, Extent);
        Height = FMath::Max(1.f, float(Extent.Z * 2.));
        Model->GetSkeletalMeshComponent()->SetMobility(EComponentMobility::Movable);
        TargetYaw = Yaw = Model->GetActorRotation().Yaw;
        break;
    }
}

void UOrysaLobbySubsystem::Tick(float DeltaSeconds)
{
    if (!Model.IsValid()) return;
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    if (!PC || !PC->IsLocalController()) return;
    if (!View.IsValid() || OwnerPC.Get() != PC)
    {
        if (!View.IsValid()) View = GetWorld()->SpawnActor<ACameraActor>();
        if (!View.IsValid()) return;
        OwnerPC = PC;
        View->GetCameraComponent()->bConstrainAspectRatio = false;
        PC->SetViewTarget(View.Get());
        PC->bShowMouseCursor = true;
        PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false));
    }
    int32 W=0, H=0;
    PC->GetViewportSize(W,H);
    if (W<1 || H<1) return;
    float X=0.f, Y=0.f;
    bool bDown=false;
    PC->GetInputTouchState(ETouchIndex::Touch1,X,Y,bDown);
    if (!bDown && PC->IsInputKeyDown(EKeys::LeftMouseButton))
        bDown = PC->GetMousePosition(X,Y);
    if (bDown && !bPressed)
    {
        OriginX = PrevX = X;
        OriginY = Y;
        bDragged = false;
    }
    if (bDown)
    {
        const float Tolerance = FMath::Max(6.f, W*.012f);
        bDragged |= FMath::Abs(X-OriginX)+FMath::Abs(Y-OriginY) > Tolerance;
        TargetYaw += 245.f*(X-PrevX)/W;
        PrevX = X;
    }
    if (!bDown && bPressed && !bDragged) Shot = (Shot+1)%3;
    bPressed = bDown;
    if (PC->WasInputKeyJustPressed(EKeys::SpaceBar)) Shot = (Shot+1)%3;
    if (PC->WasInputKeyJustPressed(EKeys::Home)) { Shot=0; TargetYaw=0; }

    const float Alpha = 1.f-FMath::Exp(-DeltaSeconds*13.f);
    Yaw += FMath::FindDeltaAngleDegrees(Yaw,TargetYaw)*Alpha;
    Model->SetActorRotation(FRotator(0,Yaw,0));
    Magnification += ((Shot==0?1.f:Shot==1?1.85f:3.55f)-Magnification)
                      * (1.f-FMath::Exp(-DeltaSeconds*7.f));
    const float Aspect = float(W)/H;
    const float Dist = Height*2.8f;
    const float Span = FMath::Max(Height*1.14f/Magnification,Height*.32f/Aspect);
    const float HorizontalFov = 2.f*FMath::RadiansToDegrees(FMath::Atan(.5f*Span*Aspect/Dist));
    auto* Camera=View->GetCameraComponent();
    Camera->SetFieldOfView(HorizontalFov);
    Camera->SetAspectRatioAxisConstraint(AspectRatio_MaintainXFOV);
    const float Rise = Height*.504f*(1.f-1.f/Magnification);
    View->SetActorLocationAndRotation(Centre+FVector(-Dist,0,Rise), FRotator::ZeroRotator);
}
