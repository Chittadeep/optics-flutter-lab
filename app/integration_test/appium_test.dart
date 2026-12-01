// Entry point for the Appium Flutter Integration driver: runs LabApp with appium_flutter_server inside.
import 'package:appium_flutter_server/appium_flutter_server.dart';
import 'package:flutter_lab/main.dart';

void main() {
  initializeTest(app: const LabApp());
}
