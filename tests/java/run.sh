#!/bin/sh
# Compiles the Android-free classes with the test and runs it.
set -e
cd "$(dirname "$0")/../.."
OUT=$(mktemp -d)
SRC=src/main/java/com/irondonkey/nvidiator
javac -d "$OUT" $SRC/FlowLogic.java $SRC/ConsoleFormat.java $SRC/GestureMap.java tests/java/PlainLogicTest.java 2>/dev/null || javac -d "$OUT" $SRC/FlowLogic.java $SRC/ConsoleFormat.java tests/java/PlainLogicTest.java
java -cp "$OUT" PlainLogicTest
