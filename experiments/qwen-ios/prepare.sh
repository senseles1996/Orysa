#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
fetch() {
    local filename="build/$1" url="$2" sha="$3"
    if [[ ! -f "$filename" ]]; then
        curl --fail --location --proto '=https' --retry 2 --show-error \
            --output "$filename.part" "$url"
        printf '%s  %s\n' "$sha" "$filename.part" | shasum -a 256 -c -
        mv "$filename.part" "$filename"
    else
        printf '%s  %s\n' "$sha" "$filename" | shasum -a 256 -c -
    fi
}
case "${1:-ios}" in
    ios|ios-compile) command -v xcodegen >/dev/null && command -v xcodebuild >/dev/null ||
           { echo "iOS requires macOS, Xcode and XcodeGen" >&2; exit 2; } ;;
    linux) [[ "$(uname -sm)" == "Linux x86_64" ]] || exit 2 ;;
    *) echo "Usage: bash prepare.sh [ios|ios-compile|linux]" >&2; exit 2 ;;
esac
release=https://github.com/ggml-org/llama.cpp/releases/download/b13895/llama-b13895
if [[ "${1:-ios}" == ios-compile ]]; then
    # Temporary dummy resource for CI build/link only, never used for inference.
    [[ ! -e build/weights.gguf ]] || { echo "Requires an empty build directory" >&2; exit 2; }
    trap 'rm -f build/weights.gguf' EXIT
    printf 'build check only\n' > build/weights.gguf
else
    fetch weights.gguf \
        https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/f6d5376be1edb4d416d56da11e5397a961aca8ae/Qwen3.5-2B-Q4_K_M.gguf \
        aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223
fi
fetch xcframework.zip "$release-xcframework.zip" \
    8c03f6c2141907517307abf50d632bec4a3ad0961c1d960921f10d73827c8d4c
unzip -oq build/xcframework.zip -d build
if [[ "${1:-ios}" == linux ]]; then
    fetch bin-ubuntu-x64.tar.gz "$release-bin-ubuntu-x64.tar.gz" \
        81ceae9d635a396eb11a4e4d57249a70f5a59861aa32b8f43ff191abae753ae3
    tar xzf build/bin-ubuntu-x64.tar.gz -C build
    dir=build/llama-b13895
    g++ -std=c++17 -O2 -Wall -Wextra -Werror \
        -Ibuild/build-apple/llama.xcframework/ios-arm64/llama.framework/Headers \
        -L"$dir" linux.cpp -lllama -lggml -o "$dir/probe"
    LD_LIBRARY_PATH="$dir" "$dir/probe" build/weights.gguf 2>build/probe.log | tee build/probe.txt
else
    xcodegen generate
    xcodebuild -quiet -project LW9Probe.xcodeproj -scheme LW9Probe -configuration Release \
        -destination 'generic/platform=iOS' -derivedDataPath build/Derived CODE_SIGNING_ALLOWED=NO build
    cmp build/weights.gguf build/Derived/Build/Products/Release-iphoneos/LW9Probe.app/weights.gguf
    test -s build/Derived/Build/Products/Release-iphoneos/LW9Probe.app/Frameworks/llama.framework/llama
    if [[ "${1:-ios}" == ios-compile ]]; then
        # No simulator slice is shipped. Check source against its SDK without linking.
        xcrun --sdk iphonesimulator clang++ -std=c++17 -fobjc-arc -fblocks -fsyntax-only \
            -target arm64-apple-ios16.4-simulator -Fbuild/build-apple/llama.xcframework/ios-arm64 main.mm
        echo "Device build + simulator SDK syntax only. No inference run."
    else
        echo "Open LW9Probe.xcodeproj and select a signing team and a real iPhone."
    fi
fi
