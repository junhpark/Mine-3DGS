#!/usr/bin/env bash
# The visual-real job's COLMAP 4.0.4 (docs/PHASE9_CONTRACT.md §5.10, §12.2): the whole recipe.
#
# The job caches the install prefix under a key that ends with the sha256 of this file, so an
# edit to the package list, the pinned commit or the build flags is a cache miss and a new build,
# never an old binary restored under the same key. `check` runs on every job, hit or miss: the
# colmap on PATH must print this version and this commit and must list global_mapper.
#
#   deps          apt: 4.0.4 doc/install.rst's Ubuntu list verbatim, and ffmpeg (every job:
#                 the cached binary links these shared libraries)
#   build PREFIX  clone the 4.0.4 tag, check its commit, configure, build, install into PREFIX
#   check         the colmap on PATH is this build
set -euo pipefail

COLMAP_TAG=4.0.4
COLMAP_COMMIT=9c23f6942fe69962e06030905e77067c8673382f
APT_PACKAGES=(
  git cmake ninja-build build-essential
  libboost-program-options-dev libboost-graph-dev libboost-system-dev
  libeigen3-dev libopenimageio-dev openimageio-tools libmetis-dev
  libgoogle-glog-dev libgtest-dev libgmock-dev libsqlite3-dev libglew-dev
  qt6-base-dev libqt6opengl6-dev libqt6openglwidgets6
  libcgal-dev libceres-dev libsuitesparse-dev libcurl4-openssl-dev libssl-dev
  libmkl-full-dev
  ffmpeg
)
# GUI, OpenGL, CUDA and tests off (§5.10); ccache and ONNX (learned features, unused by SIFT
# and the global mapper) off too (D9). faiss and PoseLib come by FetchContent.
CMAKE_FLAGS=(
  -GNinja -DCMAKE_BUILD_TYPE=Release
  -DGUI_ENABLED=OFF -DOPENGL_ENABLED=OFF -DCUDA_ENABLED=OFF -DTESTS_ENABLED=OFF
  -DCCACHE_ENABLED=OFF -DONNX_ENABLED=OFF
)

case "${1:-}" in
  deps)
    sudo apt-get update
    sudo -E apt-get install -y "${APT_PACKAGES[@]}"
    # install.rst: Ubuntu's OpenImageIO CMake config wants the OpenCV include directory
    sudo mkdir -p /usr/include/opencv4
    ;;
  build)
    prefix="${2:?usage: $0 build PREFIX}"
    start=$(date +%s)
    git clone --depth 1 --branch "$COLMAP_TAG" https://github.com/colmap/colmap.git /tmp/colmap-src
    # the tag must still name the commit the local 4.0.4 build was checked against
    head=$(git -C /tmp/colmap-src rev-parse HEAD)
    test "$head" = "$COLMAP_COMMIT" \
      || { echo "tag $COLMAP_TAG is $head, not $COLMAP_COMMIT"; exit 1; }
    cmake -S /tmp/colmap-src -B /tmp/colmap-build "${CMAKE_FLAGS[@]}" \
      -DCMAKE_INSTALL_PREFIX="$prefix" > /tmp/colmap-configure.log 2>&1 \
      || { cat /tmp/colmap-configure.log; exit 1; }
    grep -E 'Found (BLAS|LAPACK)|ONNX|Build type' /tmp/colmap-configure.log || true
    echo "configure took $(( $(date +%s) - start )) s"
    ninja -C /tmp/colmap-build install > /tmp/colmap-build.log 2>&1 \
      || { tail -n 200 /tmp/colmap-build.log; exit 1; }
    took=$(( $(date +%s) - start ))
    echo "COLMAP $COLMAP_TAG configure + build + install took $took s on $(nproc) cores"
    ;;
  check)
    command -v colmap
    colmap -h > /tmp/colmap-h.txt 2>&1
    head -n 2 /tmp/colmap-h.txt
    # banner: "COLMAP 4.0.4 -- ..." then "(Commit 9c23f69 on <date> without CUDA)"
    head -n 1 /tmp/colmap-h.txt | grep -q "^COLMAP $COLMAP_TAG " \
      || { echo "the colmap on PATH is not $COLMAP_TAG"; exit 1; }
    built=$(sed -n 's/^(Commit \([0-9a-f]\{7,\}\) on .*/\1/p' /tmp/colmap-h.txt)
    test -n "$built" && [[ "$COLMAP_COMMIT" == "$built"* ]] \
      || { echo "the colmap on PATH was built from '${built}', not $COLMAP_COMMIT"; exit 1; }
    colmap help > /tmp/colmap-help.txt 2>&1
    grep -E '^\s*global_mapper\s*$' /tmp/colmap-help.txt
    ;;
  *)
    echo "usage: $0 deps | build PREFIX | check" >&2
    exit 2
    ;;
esac
