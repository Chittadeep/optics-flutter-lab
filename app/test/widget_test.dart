import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_lab/main.dart';

void main() {
  testWidgets('lab page renders', (tester) async {
    await tester.pumpWidget(const LabApp());
    expect(find.text('Continue'), findsOneWidget);
  });
}
