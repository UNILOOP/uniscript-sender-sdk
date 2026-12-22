<?php

declare(strict_types=1);

namespace Uniscript\Sender;

/** Request fields only. Resolution and pricing are determined by Uniscript. */
final class Terms
{
    public static function quantity(int|float $quantity, string $unit, array $packChoices = []): array
    {
        $terms = compact('quantity', 'unit');
        if ($packChoices) {
            $terms['package_item_keys'] = array_keys($packChoices);
            $terms['package_pack_choices'] = $packChoices;
        }
        return $terms;
    }

    public static function dose(
        string $concept,
        string $frequency,
        int $daysSupply,
        ?string $variation = null,
        ?string $amount = null,
        ?string $unit = null,
    ): array {
        if (($amount === null) !== ($unit === null) || ($variation !== null && $amount !== null)) {
            throw new \InvalidArgumentException('Choose a variation or provide both dose amount and unit.');
        }
        return array_filter([
            'drug_concept_uuid' => $concept,
            'frequency' => $frequency,
            'days_supply' => $daysSupply,
            'dose_variation_uuid' => $variation,
            'dose_amount' => $amount,
            'dose_unit' => $unit,
        ], static fn ($value) => $value !== null);
    }
}
