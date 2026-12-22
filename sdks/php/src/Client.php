<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Client
{
    public OAuth $oauth;
    public SenderRegistrations $senderRegistrations;
    public Auth $auth;
    public ControlledSubstance $controlledSubstance;
    public Drugs $drugs;
    public Erx $erx;
    public FulfillmentRequests $fulfillmentRequests;
    public Integrations $integrations;
    public OrderDrafts $orderDrafts;
    public OrderSelection $orderSelection;
    public Orders $orders;
    public Pharmacies $pharmacies;
    public Sender $sender;
    public WebhookDeliveries $webhookDeliveries;
    public WebhookEndpoints $webhookEndpoints;
    public WebhookEvents $webhookEvents;

    public function __construct(
        ?string $origin = null,
        ?string $keyIdentifier = null,
        #[\SensitiveParameter] ?string $secret = null,
        string $environment = 'sandbox',
        ?string $clientId = null,
        #[\SensitiveParameter] ?string $clientSecret = null,
        Transport $transport = new CurlTransport(),
    ) {
        $hosts = ['sandbox' => 'dev.uniscript.com', 'production' => 'app.uniscript.com'];
        $hosted = $hosts[$environment] ?? throw new \InvalidArgumentException('Expected sandbox or production.');
        $origin ??= 'https://' . $hosted;
        $normalized = strtolower((string) parse_url($origin, PHP_URL_HOST));
        if (in_array($normalized, $hosts, true) && $normalized !== $hosted) {
            throw new \InvalidArgumentException('Uniscript host does not match environment.');
        }
        $http = new Http($origin, $keyIdentifier, $secret, $environment, $clientId, $clientSecret, $transport);
        $this->oauth = new OAuth($http);
        $this->senderRegistrations = new SenderRegistrations($http);
        $this->auth = new Auth($http);
        $this->controlledSubstance = new ControlledSubstance($http);
        $this->drugs = new Drugs($http);
        $this->erx = new Erx($http);
        $this->fulfillmentRequests = new FulfillmentRequests($http);
        $this->integrations = new Integrations($http);
        $this->orderDrafts = new OrderDrafts($http);
        $this->orderSelection = new OrderSelection($http);
        $this->orders = new Orders($http);
        $this->pharmacies = new Pharmacies($http);
        $this->sender = new Sender($http);
        $this->webhookDeliveries = new WebhookDeliveries($http);
        $this->webhookEndpoints = new WebhookEndpoints($http);
        $this->webhookEvents = new WebhookEvents($http);
    }

    public static function idempotencyKey(): string
    {
        return bin2hex(random_bytes(16));
    }
}
