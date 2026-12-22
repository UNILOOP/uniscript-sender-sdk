require "minitest/autorun"
require_relative "../examples/operations"
require_relative "../examples/workflows"

class RecordingClient < Uniscript::Client
  attr_reader :calls, :responses

  def initialize(**options)
    super
    @calls, @responses = [], []
  end

  def respond(body, status: 200, headers: {})
    response = Net::HTTPResponse.new("1.1", status.to_s, "test")
    response["Content-Type"] = "application/json; charset=utf-8"
    headers.each { |k, v| response[k] = v }
    response.define_singleton_method(:body) { JSON.generate(body) }
    responses << response
    self
  end

  def perform(req)
    calls << req
    respond({ data: {}, meta: { request_id: "test" } }) if responses.empty?
    responses.shift
  end
end

class SDKTest < Minitest::Test
  ROOT = File.expand_path("../../..", __dir__)
  ORIGIN = "https://sender.example.test"
  GRANT = { token_type: "uniscript_hmac", connection_id: "conn", key_identifier: "abc",
            environment: "sandbox", secret: "issued" }

  def setup
    @client = RecordingClient.new(origin: ORIGIN, key_identifier: "demo", secret: "private",
                                  client_id: "app", client_secret: "password", max_retries: 1)
  end

  def load_json(path)
    JSON.parse(File.read(File.join(ROOT, path)))
  end

  def test_operation_examples
    cases = load_json("conformance/cases.json")
    ops = load_json("contract/operations.json")
    ops.each do |id, op|
      args = cases.fetch(id)
      Operations.public_send(id.tr(".-", "__"), @client)
      req = @client.calls.last
      assert_equal op["method"], req.method, id
      path, query = req.path.split("?")
      assert_equal op["path"].gsub(/{(\w+)}/) { args["path"].fetch($1) }, path, id
      assert_equal Uniscript::Signing.query(args["query"]), query.to_s, id
      args["headers"].each { |k, v| assert_equal v, req[k], id }
      if args.key?("body")
        assert_equal args["body"], JSON.parse(req.body), id
      else
        assert_nil req.body
      end
    end
    assert_equal ops.size, @client.calls.size
  end

  def test_signing_vectors
    load_json("conformance/vectors.json").each do |v|
      assert_equal v["canonical"], Uniscript::Signing.canonical(v["query"])
      assert_equal v["signature"], Uniscript::Signing.signature(
        secret: v["secret"], method: v["method"], path: v["path"], query: v["query"],
        body: v["body"], timestamp: v["stamp"], nonce: v["nonce"], environment: v["env"]
      )
    end
    assert_equal "x=%2A~%20%2B", Uniscript::Signing.canonical("x=*~+%2B")
  end

  def test_raw_bytes_and_paths
    @client.orders.retrieve("a/b +")
    assert_equal "/api/v1/orders/a%2Fb%20%2B", @client.calls.last.path
    @client.orders.create(body: nil)
    assert_equal "null", @client.calls.last.body
    assert_raises(ArgumentError) { @client.orders.retrieve("..") }
    assert_raises(ArgumentError) { Uniscript::Client.new(origin: "http://sender.example.test") }
    assert_raises(ArgumentError) { Uniscript::Client.new(origin: "#{ORIGIN}/api") }
    refute_includes @client.inspect, "private"
  end

  def authorize(**opts)
    @client.oauth.authorize(redirect_uri: "https://client.example.test/callback",
                            scopes: %w[auth:test pharmacies:read], **opts)
  end

  def test_pkce_and_callback_guards
    pending = authorize(installation_id: "installation", organization_hint: "hint", medication_mode: "otc_only")
    params = URI.decode_www_form(URI(pending.url).query).to_h
    assert_equal %w[installation hint otc_only], params.values_at("installation_id", "organization_hint", "medication_mode")
    assert_equal "auth:test pharmacies:read", params["scope"]
    assert_equal "S256", params["code_challenge_method"]
    refute_includes pending.url, "password"
    assert_raises(Uniscript::StateError) { @client.oauth.callback(pending, state: "wrong", code: "code") }
    expired = authorize(ttl: -1)
    assert_raises(Uniscript::StateError) { @client.oauth.callback(expired, state: expired.state, code: "code") }
    denied = authorize
    assert_nil Guides.callback(@client, denied, { "state" => denied.state, "error" => "access_denied" })
    assert_empty @client.calls
    @client.respond(GRANT)
    installation = Guides.callback(@client, pending, { "state" => pending.state, "code" => "code" })
    req = @client.calls.last
    assert_equal "Basic #{Base64.strict_encode64("app:password")}", req["Authorization"]
    verifier = JSON.parse(req.body).fetch("code_verifier")
    assert_equal params["code_challenge"], Base64.urlsafe_encode64(OpenSSL::Digest::SHA256.digest(verifier), padding: false)
    installation.auth.test
    assert_equal "abc", installation.calls.last["X-Uniscript-Key"]
    assert_raises(Uniscript::StateError) { @client.oauth.callback(pending, state: pending.state, code: "code") }
    assert_equal 1, @client.calls.size
  end

  def test_page_and_cursor_pagination
    @client.respond({ data: [1], meta: { pagination: { current_page: 1, last_page: 3 } } })
           .respond({ data: [2], links: { next: "https://other.test/?page=3" } })
           .respond({ data: [3] })
    assert_equal [1, 2, 3], Guides.pagination(@client)
    assert_equal "/api/v1/order-selection/offering-catalogs?per_page=10&include_dose_fulfillment=1&page=3",
                 @client.calls.last.path
    @client.respond({ data: [4], meta: { next_before: "a+b" } }).respond({ data: [5] })
    assert_equal [4, 5], @client.fulfillment_requests.list.auto_paging_each.to_a
    assert_equal "/api/v1/fulfillment-requests?before=a%2Bb", @client.calls.last.path
  end

  def test_errors_retries_and_mutations
    @client.respond({ code: "busy" }, status: 429, headers: { "Retry-After" => "0" })
    @client.orders.list
    refute_equal(*@client.calls.map { |r| r["X-Uniscript-Nonce"] })
    @client.respond({ code: "busy" }, status: 503)
    assert_raises(Uniscript::ServerError) { @client.orders.create(body: {}) }
    assert_equal 3, @client.calls.size
    @client.respond({ error: "invalid_grant" }, status: 400)
    error = assert_raises(Uniscript::OAuthError) { @client.oauth.token(body: {}) }
    assert_equal "invalid_grant", error.code
    @client.respond({ code: "invalid", meta: { request_id: "r" }, errors: { qty: ["required"] } }, status: 422)
    assert_equal "r", Guides.errors(@client, "o")[:request_id]
  end

  def test_webhooks
    raw = '{"event_type":"future.✓","extra":1}'
    stamp = Time.now.to_i
    mac = OpenSSL::HMAC.hexdigest("SHA256", "key", "#{stamp}.evt.#{raw}")
    headers = { "uniexchange-timestamp" => stamp.to_s, "Uniexchange-Event-Id" => "evt",
                "Uniexchange-Signature-Version" => "v1", "Uniexchange-Signature" => "v1=#{mac}" }
    assert_equal [:unrecognized, JSON.parse(raw)], Guides.route(Guides.verify(raw, headers, "key"))
    assert_nil Guides.verify(raw + " ", headers, "key")
    refute Uniscript::Webhooks.verify(raw: raw, headers: headers, secret: "key", now: stamp + 301)
    refute Uniscript::Webhooks.verify(raw: raw, headers: headers, secret: "key", now: stamp - 301)
  end

  def test_order_and_dose
    submission = Uniscript::Response.new(202, { "data" => { "status" => "awaiting_patient_selection",
                                                            "order_draft" => { "uuid" => "d" } } })
    error = assert_raises(Uniscript::DraftPending) { @client.orders.track(submission, timeout: 0) }
    assert_equal "d", error.draft_id
    @client.respond({ data: { order: { uuid: "new" } } }).respond({ data: { status: "submitted" } })
    assert_equal "submitted", Guides.track(@client, submission)["status"]
    assert_equal "/api/v1/orders/new", @client.calls.last.path
    assert @client.calls.all? { |c| c.method == "GET" }
    Guides.resolve(@client, "entry", "concept")
    assert_equal "2.5", JSON.parse(@client.calls.last.body)["dose_amount"]
    assert_raises(ArgumentError) do
      @client.order_selection.dose(drug_concept_uuid: "concept", days_supply: 1, frequency: "once_daily",
                                   dose_amount: "1.00")
    end
  end

  def test_workflow_examples
    env = { "UNISCRIPT_ORIGIN" => ORIGIN, "UNISCRIPT_SECRET" => "private", "UNISCRIPT_KEY" => "demo",
            "UNISCRIPT_CLIENT_ID" => "id", "UNISCRIPT_CLIENT_SECRET" => "secret" }
    assert_equal ORIGIN, Guides.credentials(env).origin
    assert_equal ORIGIN, Guides.authorize(env).first.origin
    assert_equal "test", Guides.signing(@client)
    pending = authorize
    Workflows.connect(@client.respond(GRANT), pending, pending.state, "code")
    assert_equal({ "connection_id" => "conn" }, JSON.parse(@client.calls.last.body))
    pending = authorize
    assert_equal :duplicate_rejected, Workflows.reuse(@client.respond(GRANT), pending, pending.state, "code")
    @client.respond({ data: [{ entries: [{ uuid: "entry" }] }] })
           .respond({ data: { selected_option: { pricing: { total: "3.2100" } } } })
    assert_equal "3.2100", Workflows.pricing(@client)
    @client.respond({}).respond({ data: { dose_variations: [{ uuid: "dose" }] } })
    Workflows.dose(@client, "concept")
    assert_equal "dose", JSON.parse(@client.calls.last.body)["dose_variation_uuid"]
    order, key = Guides.build(@client, "entry")
    @client.respond({ data: { order_uuid: "submitted" } })
    Workflows.submit(@client, order, key)
    assert_equal key, @client.calls[-2]["Idempotency-Key"]
    @client.respond({ data: { order_draft: { uuid: "d" } } }).respond({ data: { order: { uuid: "o" } } })
    Workflows.patient(@client, order, "another-key")
    assert_equal "/api/v1/orders/o", @client.calls.last.path
    Workflows.documents(@client, "o", "a" * 64)
    @client.respond({ data: {} }).respond({ data: { uuid: "f" } })
    Workflows.fulfillment(@client, "o", "m", "k", "a", "f")
    assert_equal "/api/v1/fulfillment-requests/f/evidence/a", @client.calls.last.path
    @client.respond({}).respond({ data: { one_time_secret: "key", endpoint: { uuid: "e" } } })
    Workflows.webhooks(@client) { |secret| assert_equal "key", secret }
    @client.respond({}).respond({}).respond({ data: { references: { transaction_uuid: "t" } } })
    Workflows.erx(@client, "pharmacy")
    assert_equal "/api/v1/erx/transactions/t", @client.calls.last.path
    Workflows.direct(@client, {})
    Workflows.discovery(@client, "test")
    @client.respond({ data: { one_time_secret: { plaintext_once: "hook" } } })
    Workflows.uniemr(@client) { |secret| assert_equal "hook", secret }
  end
end

class HostedTest < Minitest::Test
  def test_hosted_consent
    [{}, { environment: "production" }].each do |options|
      client = Uniscript::Client.new(client_id: "test", **options)
      url = URI(client.oauth.authorize(redirect_uri: "https://client.example.test/callback", scopes: ["auth:test"]).url)
      assert_equal options.empty? ? "dev.uniscript.com" : "app.uniscript.com", url.host
      assert_equal options.fetch(:environment, "sandbox"), URI.decode_www_form(url.query).to_h["environment"]
    end
    assert_raises(ArgumentError) { Uniscript::Client.new(origin: "https://app.uniscript.com", environment: "sandbox") }
  end
end
