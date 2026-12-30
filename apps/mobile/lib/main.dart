import 'package:flutter/material.dart';
import 'screens/live_ride_screen.dart';
import 'services/live_ride_service.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const NagarMobileApp());
}

class NagarMobileApp extends StatelessWidget {
  const NagarMobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    const defaultHost = String.fromEnvironment(
      'NAGAR_SERVER_HOST',
      defaultValue: '10.0.2.2',
    );
    final rideService = LiveRideService(
      aiWorkerBaseUrl: 'http://$defaultHost:8000',
      coreApiBaseUrl: 'http://$defaultHost:8080/api/v1',
    );

    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'NAGAR-X',
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0A0F1A),
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFFEF4444),
          brightness: Brightness.dark,
        ),
      ),
      home: Scaffold(
        body: LiveRideScreen(
          rideService: rideService,
          initialHost: defaultHost,
        ),
      ),
    );
  }
}
