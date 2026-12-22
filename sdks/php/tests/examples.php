<?php

declare(strict_types=1);

use Uniscript\Sender\Client;

$operations = require __DIR__ . '/../examples/operations.php';
$workflows = require __DIR__ . '/../examples/workflows.php';
[, $origin, $name, $account] = $argv;
$account = in_array($account, ['uniemr', 'installation'], true) ? $account : 'direct';
$client = new Client($origin, $account, "fixture-$account", 'sandbox', 'fixture-app', 'fixture-secret');

if ($name === 'guides') {
    $client = sender($origin, 'direct', 'fixture-direct');
    $uuid = '00000000-0000-4000-8000-000000000001';
    [$order, $key] = sampleOrder($uuid);
    if (count(catalogs($client)) !== 2 || compare($client, $uuid, $uuid)[0] !== "24.5000"
        || readOrder($client, '00000000-0000-4000-8000-000000000099') !== 'not_found'
        || track($client, $order, $key)?->order_uuid !== $uuid) {
        throw new RuntimeException('Guide response mismatch.');
    }
} elseif (str_starts_with($name, 'flow.')) {
    $cases = json_decode(file_get_contents(__DIR__ . '/../../../conformance/cases.json'), true);
    $result = $workflows($name, $client, $origin, $cases);
    $valid = match ($name) {
        'flow.catalog-and-pricing' => $result === "19.9000",
        'flow.dose-and-pharmacy-options' => count($result) === 2,
        'flow.submit-and-track' => $result === [],
        'flow.patient-choice' => $result === 'pending',
        'flow.documents-and-attachments' => $result === 'expired',
        'flow.fulfillment-and-evidence' => str_starts_with($result, '%PDF'),
        'flow.webhook-lifecycle' => $result === 'deleted',
        'flow.erx-acceptance' => $result === 'mapped_to_order',
        'flow.discovery' => $result === 'available',
        default => $result === true,
    };
    if (!$valid) {
        throw new RuntimeException("Unexpected result for $name");
    }
} else {
    $operations($name, $client);
}
