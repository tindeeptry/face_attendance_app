import 'dart:io';
import 'package:flutter/material.dart';
import 'package:camera/camera.dart';
import 'package:geolocator/geolocator.dart';
import 'package:geocoding/geocoding.dart';
import '../services/api_service.dart';

class CheckinScreen extends StatefulWidget {
  const CheckinScreen({super.key});
  @override
  State<CheckinScreen> createState() => _CheckinScreenState();
}

class _CheckinScreenState extends State<CheckinScreen>
    with WidgetsBindingObserver {

  CameraController? _ctrl;
  List<CameraDescription> _cameras = [];

  bool   _cameraReady  = false;
  bool   _processing   = false;
  String _gpsStatus    = 'Đang lấy GPS...';
  bool   _gpsOk        = false;
  double? _lat, _lng;
  String  _address     = '';

  Map<String, dynamic>? _result;

  static const _green  = Color(0xFF00E676);
  static const _red    = Color(0xFFEF5350);
  static const _yellow = Color(0xFFFFCA28);
  static const _card   = Color(0xFF112240);
  static const _muted  = Color(0xFF78909C);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _initCamera();
    _getLocation();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _ctrl?.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (_ctrl == null || !_ctrl!.value.isInitialized) return;
    if (state == AppLifecycleState.inactive) {
      _ctrl?.dispose();
    } else if (state == AppLifecycleState.resumed) {
      _initCamera();
    }
  }

  Future<void> _initCamera() async {
    try {
      _cameras = await availableCameras();
      final front = _cameras.firstWhere(
        (c) => c.lensDirection == CameraLensDirection.front,
        orElse: () => _cameras.first,
      );
      _ctrl = CameraController(
        front,
        ResolutionPreset.high,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );
      await _ctrl!.initialize();
      if (mounted) setState(() => _cameraReady = true);
    } catch (e) {
      debugPrint('Camera error: $e');
    }
  }

  Future<void> _getLocation() async {
    try {
      LocationPermission perm = await Geolocator.checkPermission();
      if (perm == LocationPermission.denied) {
        perm = await Geolocator.requestPermission();
      }
      if (perm == LocationPermission.deniedForever) {
        setState(() {
          _gpsStatus = 'GPS bị từ chối vĩnh viễn';
          _gpsOk     = false;
        });
        return;
      }

      final pos = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 10),
      );

      _lat = pos.latitude;
      _lng = pos.longitude;

      try {
        await setLocaleIdentifier("vi_VN"); 
        
        final placemarks = await placemarkFromCoordinates(
          pos.latitude, 
          pos.longitude,
        );
        
        if (placemarks.isNotEmpty) {
          final p = placemarks.first;
          _address = [
            p.street, 
            p.subAdministrativeArea, 
            p.administrativeArea
          ].where((s) => s != null && s!.isNotEmpty).join(', ');
        }
      } catch (e) {
        debugPrint("Geocoding error: $e");
        _address = '';
      }

      if (mounted) {
        setState(() {
          _gpsOk     = true;
          _gpsStatus = 'GPS: ${pos.latitude.toStringAsFixed(5)}, '
                       '${pos.longitude.toStringAsFixed(5)} '
                       '(±${pos.accuracy.round()}m)';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _gpsStatus = 'Không lấy được GPS';
          _gpsOk     = false;
        });
      }
    }
  }

  Future<void> _doCheckin() async {
    if (_processing || !_cameraReady) return;
    setState(() { _processing = true; _result = null; });

    try {
      Map<String, dynamic>? bestSuccess;
      Map<String, dynamic>? lastFail;

      for (int i = 0; i < 3; i++) {
        try {
          final xFile = await _ctrl!.takePicture();
          final file  = File(xFile.path);

          final data = await ApiService.checkin(
            imageFile: file,
            latitude : _lat,
            longitude: _lng,
            address  : _address.isNotEmpty ? _address : null,
          );

          if (data['success'] == true) {
            if (bestSuccess == null ||
                (data['confidence'] ?? 999) < (bestSuccess['confidence'] ?? 999)) {
              bestSuccess = data;
            }
            break;
          } else if (data['error'] == 'cooldown') {
            lastFail = data;
            break;
          } else {
            lastFail = data;
          }

          if (i < 2) await Future.delayed(const Duration(milliseconds: 400));
        } catch (e) {
          debugPrint('Shot $i error: $e');
        }
      }

      if (mounted) {
        setState(() {
          _result     = bestSuccess ?? lastFail ?? {
            'success': false,
            'error'  : 'unknown',
            'message': 'Không nhận diện được. Thử lại!'
          };
          _processing = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _result = {'success': false, 'error': 'connection',
                     'message': 'Lỗi: $e'};
          _processing = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('📸 CHẤM CÔNG'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => Navigator.pop(context),
        ),
      ),
      body: Column(children: [

        Expanded(
          flex: 5,
          child: Stack(children: [

            if (_cameraReady && _ctrl != null)
              SizedBox.expand(
                child: ClipRect(
                  child: OverflowBox(
                    alignment: Alignment.center,
                    child: FittedBox(
                      fit: BoxFit.cover,
                      child: SizedBox(
                        width:  _ctrl!.value.previewSize!.height,
                        height: _ctrl!.value.previewSize!.width,
                        child: CameraPreview(_ctrl!),
                      ),
                    ),
                  ),
                ),
              )
            else
              Container(
                color: Colors.black,
                alignment: Alignment.center,
                child: const CircularProgressIndicator(
                  color: Color(0xFF00E676)),
              ),

            Center(
              child: Container(
                width: 200, height: 250,
                decoration: BoxDecoration(
                  border: Border.all(
                    color: _processing
                      ? _yellow
                      : _green.withOpacity(0.7),
                    width: 2,
                  ),
                  borderRadius: BorderRadius.circular(16),
                ),
              ),
            ),

            Positioned(
              bottom: 12, left: 0, right: 0,
              child: Center(
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
                  decoration: BoxDecoration(
                    color: Colors.black54,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    _processing ? 'Đang nhận diện...' : 'Đặt khuôn mặt vào khung',
                    style: TextStyle(
                      color: _processing ? _yellow : Colors.white70,
                      fontSize: 13,
                    ),
                  ),
                ),
              ),
            ),
          ]),
        ),

        Container(
          color: const Color(0xFF0A1628),
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
          child: Column(children: [

            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: _card,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFF1E3A5F)),
              ),
              child: Row(children: [
                Icon(Icons.location_on,
                  size: 16,
                  color: _gpsOk ? _green : _yellow),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(_gpsStatus,
                    style: TextStyle(
                      fontSize: 12,
                      color: _gpsOk ? _green : _yellow),
                    overflow: TextOverflow.ellipsis),
                ),
                if (!_gpsOk)
                  GestureDetector(
                    onTap: _getLocation,
                    child: const Icon(Icons.refresh, size: 16, color: Color(0xFF78909C)),
                  ),
              ]),
            ),
            const SizedBox(height: 10),

            if (_processing)
              _buildLoading()
            else if (_result != null)
              _buildResult(_result!)
            else
              const SizedBox(height: 8),

            const SizedBox(height: 10),

            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: (_processing || !_cameraReady) ? null : _doCheckin,
                icon: _processing
                  ? const SizedBox(
                      width: 20, height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2, color: Color(0xFF00E676)))
                  : const Text('📸', style: TextStyle(fontSize: 20)),
                label: Text(_processing ? 'Đang xử lý...' : 'CHẤM CÔNG NGAY'),
              ),
            ),
          ]),
        ),
      ]),
    );
  }

  Widget _buildLoading() {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: const Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          SizedBox(width: 18, height: 18,
            child: CircularProgressIndicator(strokeWidth: 2, color: Color(0xFF00E676))),
          SizedBox(width: 12),
          Text('Đang nhận diện khuôn mặt...',
            style: TextStyle(color: Color(0xFF78909C), fontSize: 13)),
        ],
      ),
    );
  }

  Widget _buildResult(Map<String, dynamic> data) {
    final success  = data['success'] == true;
    final cooldown = data['error'] == 'cooldown';
    final spoof    = data['error'] == 'spoof_detected';

    Color  borderColor;
    Color  bgColor;
    String icon;
    String nameText;
    Color  nameColor;

    if (success) {
      borderColor = _green;
      bgColor     = _green.withOpacity(0.08);
      icon        = '✅';
      nameText    = data['name'] ?? '';
      nameColor   = _green;
    } else if (cooldown) {
      borderColor = _yellow;
      bgColor     = _yellow.withOpacity(0.08);
      icon        = '⏳';
      nameText    = data['name'] ?? 'Đã chấm công';
      nameColor   = _yellow;
    } else if (spoof) {
      borderColor = _red;
      bgColor     = _red.withOpacity(0.08);
      icon        = '🚫';
      nameText    = 'Phát hiện ảnh giả!';
      nameColor   = _red;
    } else {
      borderColor = _red;
      bgColor     = _red.withOpacity(0.08);
      icon        = '❌';
      nameText    = data['error'] == 'no_face'
        ? 'Không thấy khuôn mặt' : 'Không nhận ra';
      nameColor   = _red;
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: borderColor, width: 1.5),
      ),
      child: Row(children: [
        Text(icon, style: const TextStyle(fontSize: 28)),
        const SizedBox(width: 12),
        Expanded(child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(nameText,
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700,
                               color: nameColor)),
            if (success) ...[
              Text('⏰ ${data['time_in'] ?? ''}',
                style: const TextStyle(fontSize: 12, color: Color(0xFF78909C))),
              if ((data['address'] ?? '').isNotEmpty)
                Text('📍 ${data['address']}',
                  style: const TextStyle(fontSize: 11, color: Color(0xFF78909C)),
                  overflow: TextOverflow.ellipsis),
            ] else
              Text(data['message'] ?? '',
                style: TextStyle(fontSize: 12, color: nameColor.withOpacity(0.8)),
                overflow: TextOverflow.ellipsis),
          ],
        )),
      ]),
    );
  }
}
