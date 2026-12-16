<?php
// Ghaymah's heart counter. Upload to public_html on makkahcloud.com (cPanel), so it lives at
// https://makkahcloud.com/heart.php
//
// It keeps ONE anonymous number. It stores no name, IP address or cookie, and writes no logs.
// GET  -> {"count": N}
// POST -> adds 1 and returns {"count": N}. Anyone may press as often as they like.

$allowed = ['https://ghaymah.makkahcloud.com'];
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if (in_array($origin, $allowed, true)) {
    header('Access-Control-Allow-Origin: ' . $origin);
    header('Vary: Origin');
}
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
if ($method === 'OPTIONS') { http_response_code(204); exit; }
if ($method !== 'GET' && $method !== 'POST') { http_response_code(405); echo '{"error":"method"}'; exit; }
if ($method === 'POST' && !in_array($origin, $allowed, true)) { http_response_code(403); echo '{"error":"origin"}'; exit; }

// The number is kept one folder ABOVE public_html, so nobody can download or overwrite the file directly.
$file = dirname(__DIR__) . '/ghaymah-heart-count.txt';
$fp = @fopen($file, 'c+');
if (!$fp) { http_response_code(500); echo '{"error":"storage"}'; exit; }

flock($fp, $method === 'POST' ? LOCK_EX : LOCK_SH);
$count = (int) stream_get_contents($fp);
if ($method === 'POST') {
    $count++;
    ftruncate($fp, 0);
    rewind($fp);
    fwrite($fp, (string) $count);
    fflush($fp);
}
flock($fp, LOCK_UN);
fclose($fp);

echo json_encode(['count' => $count]);
