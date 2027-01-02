#import <UIKit/UIKit.h>
#import <mach/mach.h>
#import <sys/utsname.h>
#include <algorithm>
#include <atomic>
#include "Probe.hpp"

static std::atomic_bool stopProbe{false};
static double footprint() {
    task_vm_info_data_t data{};
    mach_msg_type_number_t count = TASK_VM_INFO_COUNT;
    const auto status = task_info(mach_task_self(), TASK_VM_INFO,
        reinterpret_cast<task_info_t>(&data), &count);
    return status == KERN_SUCCESS ? data.phys_footprint / 1048576.0 : -1;
}

static NSString *thermal() {
    switch (NSProcessInfo.processInfo.thermalState) {
        case NSProcessInfoThermalStateNominal: return @"nominal";
        case NSProcessInfoThermalStateFair: return @"fair";
        case NSProcessInfoThermalStateSerious: return @"serious";
        case NSProcessInfoThermalStateCritical: return @"critical";
        default: return @"unknown";
    }
}

@interface ProbeView : UIViewController
@property(nonatomic, strong) UITextView *report;
@property(nonatomic, strong) UIButton *run;
@end

@implementation ProbeView
- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor = UIColor.systemBackgroundColor;
    self.report = [[UITextView alloc] init];
    self.report.editable = NO;
    self.report.font = [UIFont preferredFontForTextStyle:UIFontTextStyleBody];
    self.report.adjustsFontForContentSizeCategory = YES;
    self.report.text = [NSUserDefaults.standardUserDefaults stringForKey:@"last"] ?:
        @"Living Words 9.0\nQwen 3.5 2B · 6 вигаданих розмов.\n"
         "Тест працює без мережі. Залиште екран відкритим. "
         "Для експорту виділіть і скопіюйте текст.";
    self.run = [UIButton buttonWithType:UIButtonTypeSystem];
    [self.run setTitle:@"Запустити тест" forState:UIControlStateNormal];
    [self.run setTitle:@"Вимірюю…" forState:UIControlStateDisabled];
    [self.run addTarget:self action:@selector(startTest) forControlEvents:UIControlEventTouchUpInside];
    UIStackView *stack = [[UIStackView alloc] initWithArrangedSubviews:@[self.report, self.run]];
    stack.axis = UILayoutConstraintAxisVertical;
    stack.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:stack];
    UILayoutGuide *safe = self.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [stack.topAnchor constraintEqualToAnchor:safe.topAnchor],
        [stack.bottomAnchor constraintEqualToAnchor:safe.bottomAnchor],
        [stack.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:14],
        [stack.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor constant:-14],
        [self.run.heightAnchor constraintGreaterThanOrEqualToConstant:48]
    ]];
}

- (void)didReceiveMemoryWarning {
    [super didReceiveMemoryWarning];
    stopProbe = true;
}

- (void)append:(NSString *)line {
    dispatch_async(dispatch_get_main_queue(), ^{
        self.report.text = [self.report.text stringByAppendingString:line];
        [NSUserDefaults.standardUserDefaults setObject:self.report.text forKey:@"last"];
        [self.report scrollRangeToVisible:NSMakeRange(self.report.text.length, 0)];
    });
}

- (void)startTest {
    if (!self.run.enabled) return;
    self.run.enabled = NO;
    stopProbe = false;
    UIApplication.sharedApplication.idleTimerDisabled = YES;
    self.report.text = @"";
    struct utsname device{};
    uname(&device);
    [self append:[NSString stringWithFormat:
        @"LW9 · Qwen3.5-2B Q4_K_M · b13895\n%s · iOS %@ · %@\n"
         "Low power %d · %@ · %.1f MiB\n",
        device.machine, UIDevice.currentDevice.systemVersion, NSDate.date,
        NSProcessInfo.processInfo.lowPowerModeEnabled, thermal(), footprint()]];
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
        @autoreleasepool {
            try {
                double high = -1;
                auto check = [&] {
                    high = std::max(high, footprint());
                    if (stopProbe.load()) throw std::runtime_error("memory warning or app inactive");
                    if (NSProcessInfo.processInfo.thermalState >= NSProcessInfoThermalStateSerious)
                        throw std::runtime_error("thermal limit");
                };
                check();
                NSString *path = [NSBundle.mainBundle pathForResource:@"weights" ofType:@"gguf"];
                if (!path) throw std::runtime_error("Missing GGUF");
                const auto start = lw9::Clock::now();
                lw9::Runtime runtime;
                lw9::Probe model(path.fileSystemRepresentation);
                check();
                [self append:[NSString stringWithFormat:@"Load %.0f ms · %@ · %.1f MiB\n",
                              lw9::ms(start), thermal(), footprint()]];
                int index = 0;
                for (auto sample : lw9::cases) {
                    check();
                    high = footprint();
                    [self append:[NSString stringWithFormat:@"\n%d. %s\n", ++index, sample]];
                    const auto row = model.run(sample, check);
                    NSString *answer = [NSString stringWithUTF8String:row.text.c_str()] ?: @"[invalid UTF-8]";
                    [self append:[NSString stringWithFormat:
                        @"%@\nTTFT %.0f ms · total %.0f ms · tokens %d/%d · complete %d\n"
                        "Sampled max %.1f MiB · %@\n",
                        answer, row.first, row.total, row.prompt, row.generated, row.complete, high, thermal()]];
                }
                [self append:@"\nЗавершено 6/6. Перевірте зміст обох реплік.\n"];
            } catch (const std::exception &e) {
                [self append:[NSString stringWithFormat:@"\nЗупинено · %s · %@\n", e.what(), thermal()]];
            }
        }
        dispatch_async(dispatch_get_main_queue(), ^{
            UIApplication.sharedApplication.idleTimerDisabled = NO;
            self.run.enabled = YES;
        });
    });
}
@end

@interface App : UIResponder <UIApplicationDelegate>
@property(nonatomic, strong) UIWindow *window;
@end
@implementation App
- (BOOL)application:(UIApplication *)app didFinishLaunchingWithOptions:(NSDictionary *)options {
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    self.window.rootViewController = [[ProbeView alloc] init];
    [self.window makeKeyAndVisible];
    return YES;
}
- (void)applicationWillResignActive:(UIApplication *)app {
    stopProbe = true;
}
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(App.class));
    }
}
