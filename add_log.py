name: Build Android APK

"on":
  workflow_dispatch:
  push:
    branches:
      - main

jobs:
  build:
    runs-on: ubuntu-22.04

    steps:
      - name: Checkout project
        uses: actions/checkout@v4

      - name: Setup Java 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "17"

      - name: Force Java 17
        run: |
          echo "JAVA_HOME=$JAVA_HOME_17_X64" >> $GITHUB_ENV
          echo "$JAVA_HOME_17_X64/bin" >> $GITHUB_PATH
          java -version

      - name: Cache Gradle and pip only
        uses: actions/cache@v4
        with:
          path: |
            ~/.gradle
            ~/.cache/pip
          key: gradle-pip-${{ runner.os }}-${{ hashFiles('buildozer.spec') }}
          restore-keys: |
            gradle-pip-${{ runner.os }}-

      - name: Install system dependencies
        run: |
          sudo apt update
          sudo apt install -y \
            git zip unzip python3-pip python3-venv \
            autoconf automake libtool libtool-bin libltdl-dev \
            pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
            cmake libffi-dev libssl-dev m4

      - name: Install Buildozer
        run: |
          python3 -m pip install --upgrade pip setuptools wheel
          python3 -m pip install "cython==0.29.36"
          python3 -m pip install buildozer

      - name: Clean failed Buildozer cache
        run: |
          rm -rf .buildozer
          rm -rf ~/.buildozer/android/platform/build-*

      - name: Run prebuild check
        run: |
          python3 prebuild_check.py

      - name: Build APK
        shell: bash
        run: |
          set -o pipefail
          java -version
          echo "JAVA_HOME=$JAVA_HOME"
          buildozer -v android debug 2>&1 | tee buildozer_full_log.txt
          echo "Listing APK files:"
          find . -name "*.apk" -type f

      - name: Upload build log
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: buildozer-full-log
          path: buildozer_full_log.txt

      - name: Upload APK
        if: success()
        uses: actions/upload-artifact@v4
        with:
          name: survey-equipment-apk
          path: |
            bin/*.apk
            .buildozer/**/*.apk
