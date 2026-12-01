<?php
/**
 * Bentli Law — contact form handler.
 * Sends each enquiry to info@bentlilaw.com with the visitor's answers, the exact consent wording
 * they saw, which boxes were ticked, and the date and time (Chicago and UTC).
 * Needs PHP with mail() enabled (standard on cPanel hosting).
 */
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');

const TO_ADDRESS   = 'info@bentlilaw.com';
const FROM_ADDRESS = 'no-reply@bentlilaw.com';   // must be an address on the site's own domain
const FROM_NAME    = 'Bentli Law Website';

function respond(bool $ok, int $code = 200): void {
    http_response_code($code);
    echo json_encode(['ok' => $ok]);
    exit;
}
function field(string $key, int $max = 2000): string {
    $v = isset($_POST[$key]) ? (string)$_POST[$key] : '';
    $v = trim(str_replace("\0", '', $v));
    return function_exists('mb_substr') ? mb_substr($v, 0, $max) : substr($v, 0, $max);
}
function one_line(string $s): string {
    return trim(preg_replace('/[\r\n\t]+/', ' ', $s));
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') respond(false, 405);

// spam traps: hidden field must stay empty; form must have been open for a few seconds
if (field('company') !== '') respond(true);
$opened = (int)field('t', 20);
if ($opened > 0 && (microtime(true) * 1000 - $opened) < 2500) respond(true);

$name    = one_line(field('name', 200));
$email   = one_line(field('email', 200));
$phone   = one_line(field('phone', 60));
$plang   = one_line(field('preferred_language', 60));
$topic   = one_line(field('topic', 120));
$message = field('message', 5000);
$page    = one_line(field('page', 300));

$consentTerms = isset($_POST['consent_terms']);
$consentSms   = isset($_POST['consent_sms']);
$consentNews  = isset($_POST['consent_news']);

if ($name === '' || $message === '' || !filter_var($email, FILTER_VALIDATE_EMAIL) || !$consentTerms) {
    respond(false, 422);
}

$chicago = new DateTimeImmutable('now', new DateTimeZone('America/Chicago'));
$utc     = $chicago->setTimezone(new DateTimeZone('UTC'));
$box = function (bool $on): string { return $on ? '[X]' : '[ ]'; };

$lines = [
    'New message from the bentlilaw.com contact form',
    '',
    'Received:  ' . $chicago->format('F j, Y, g:i A T') . '  (' . $utc->format('Y-m-d H:i') . ' UTC)',
    'Page:      ' . ($page !== '' ? $page : '-'),
    '',
    'Full name:           ' . $name,
    'Email:               ' . $email,
    'Phone:               ' . ($phone !== '' ? $phone : '-'),
    'Preferred language:  ' . ($plang !== '' ? $plang : '-'),
    'Needs help with:     ' . ($topic !== '' ? $topic : '-'),
    '',
    'Message:',
    $message,
    '',
    'Consent boxes (as shown on the form):',
    $box($consentTerms) . ' Required: ' . one_line(field('consent_terms_text', 600)),
    $box($consentSms)   . ' Optional (text messages): ' . one_line(field('consent_sms_text', 600)),
    $box($consentNews)  . ' Optional (email updates): ' . one_line(field('consent_news_text', 600)),
    '',
    'Sent from IP: ' . ($_SERVER['REMOTE_ADDR'] ?? '-'),
];
$body = implode("\n", $lines);

$subject = 'Website inquiry: ' . $name;
$headers = [
    'From: ' . FROM_NAME . ' <' . FROM_ADDRESS . '>',
    'Reply-To: ' . '=?UTF-8?B?' . base64_encode($name) . '?= <' . $email . '>',
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
];

$sent = @mail(
    TO_ADDRESS,
    '=?UTF-8?B?' . base64_encode($subject) . '?=',
    $body,
    implode("\r\n", $headers),
    '-f' . FROM_ADDRESS
);
respond((bool)$sent, $sent ? 200 : 500);
