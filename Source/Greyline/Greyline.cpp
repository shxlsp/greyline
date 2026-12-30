#include "Greyline.h"
#include "Modules/ModuleManager.h"

class FGreylineModule : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
		UE_LOG(LogTemp, Display, TEXT("Greyline C++ module loaded (M0)."));
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FGreylineModule, Greyline, "Greyline");
