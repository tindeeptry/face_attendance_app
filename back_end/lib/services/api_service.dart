import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiService {
  static const String _keyServerUrl = 'server_url';
  static const String _defaultUrl   = 'http://192.168.1.5:5000';

  static Future<String> getServerUrl() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_keyServerUrl) ?? _defaultUrl;
  }

  static Future<void> saveServerUrl(String url) async {
    final prefs = await SharedPreferences.getInstance();
    // Bỏ dấu / cuối nếu có
    final cleaned = url.endsWith('/') ? url.substring(0, url.length - 1) : url;
    await prefs.setString(_keyServerUrl, cleaned);
  }

  static Future<Map<String, dynamic>> checkStatus() async {
    try {
      final url  = await getServerUrl();
      final resp = await http
          .get(Uri.parse('$url/api/status'))
          .timeout(const Duration(seconds: 5));

      if (resp.statusCode == 200) {
        return {'success': true, ...jsonDecode(resp.body)};
      }
      return {'success': false, 'message': 'Server lỗi: ${resp.statusCode}'};
    } catch (e) {
      return {'success': false, 'message': 'Không kết nối được: $e'};
    }
  }

  static Future<Map<String, dynamic>> checkin({
    required File imageFile,
    double? latitude,
    double? longitude,
    String? address,
  }) async {
    try {
      final url = await getServerUrl();

      final bytes  = await imageFile.readAsBytes();
      final b64    = base64Encode(bytes);

      final body = <String, dynamic>{'image': b64};
      if (latitude  != null) body['latitude']  = latitude;
      if (longitude != null) body['longitude'] = longitude;
      if (address   != null) body['address']   = address;

      final resp = await http
          .post(
            Uri.parse('$url/api/checkin'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(body),
          )
          .timeout(const Duration(seconds: 15));

      final data = jsonDecode(utf8.decode(resp.bodyBytes));
      return data;
    } on SocketException {
      return {'success': false, 'error': 'connection',
              'message': 'Không kết nối được server. Kiểm tra WiFi.'};
    } catch (e) {
      return {'success': false, 'error': 'unknown', 'message': e.toString()};
    }
  }

  static Future<Map<String, dynamic>> getToday() async {
    try {
      final url  = await getServerUrl();
      final resp = await http
          .get(Uri.parse('$url/api/attendance/today'))
          .timeout(const Duration(seconds: 8));
      return jsonDecode(utf8.decode(resp.bodyBytes));
    } catch (e) {
      return {'records': [], 'total': 0};
    }
  }

  static Future<Map<String, dynamic>> getMonth() async {
    try {
      final url  = await getServerUrl();
      final resp = await http
          .get(Uri.parse('$url/api/attendance/month'))
          .timeout(const Duration(seconds: 8));
      return jsonDecode(utf8.decode(resp.bodyBytes));
    } catch (e) {
      return {'summary': [], 'total_records': 0};
    }
  }

  static Future<List<String>> getEmployees() async {
    try {
      final url  = await getServerUrl();
      final resp = await http
          .get(Uri.parse('$url/api/employees'))
          .timeout(const Duration(seconds: 8));
      final data = jsonDecode(utf8.decode(resp.bodyBytes));
      return List<String>.from(data['employees'] ?? []);
    } catch (e) {
      return [];
    }
  }

  static Future<Map<String, dynamic>> registerFace({
    required String name,
    required List<File> images,
    void Function(int current, int total)? onProgress,
  }) async {
    try {
      final url = await getServerUrl();

      final List<String> b64Images = [];
      for (int i = 0; i < images.length; i++) {
        final bytes = await images[i].readAsBytes();
        b64Images.add(base64Encode(bytes));
        onProgress?.call(i + 1, images.length);
      }

      final resp = await http
          .post(
            Uri.parse('$url/api/register'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'name': name, 'images': b64Images}),
          )
          .timeout(const Duration(seconds: 120));

      return jsonDecode(utf8.decode(resp.bodyBytes));
    } catch (e) {
      return {'success': false, 'message': e.toString()};
    }
  }

  static Future<void> reloadModel() async {
    try {
      final url = await getServerUrl();
      await http.post(Uri.parse('$url/api/reload'))
                .timeout(const Duration(seconds: 30));
    } catch (_) {}
  }

  static Future<Map<String, dynamic>> deleteAttendance(int id) async {
    try {
      final url = await getServerUrl();

      final resp = await http
          .delete(Uri.parse('$url/api/attendance/$id'))
          .timeout(const Duration(seconds: 10));

      return jsonDecode(utf8.decode(resp.bodyBytes));
    } catch (e) {
      return {
        'success': false,
        'message': e.toString(),
      };
    }
  }
}
