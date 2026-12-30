import 'package:flutter_test/flutter_test.dart';
import 'package:nagar_mobile/main.dart';

void main() {
  testWidgets('NAGAR-X minimal full-screen Live Ride app renders', (tester) async {
    await tester.pumpWidget(const NagarMobileApp());
    expect(find.text('Tap to Start Ride'), findsOneWidget);
  });
}
