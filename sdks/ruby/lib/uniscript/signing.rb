module Uniscript
  module Signing
    module_function

    def escape(value)
      URI.encode_www_form_component(value.to_s).gsub("+", "%20").gsub("%7E", "~").gsub("*", "%2A")
    end

    def query(params)
      pairs = []
      params.each do |name, value|
        case value
        when Array then value.each { |v| pairs << ["#{name}[]", v] }
        when Hash then value.each { |k, v| pairs << ["#{name}[#{k}]", v] }
        else pairs << [name, value]
        end
      end
      URI.encode_www_form(pairs.map { |k, v| [k, { true => 1, false => 0 }.fetch(v, v.to_s)] })
    end

    DECIMAL = /\A[+-]?\d+(?:\.\d+)?\z/

    def canonical(query)
      grouped = {}
      URI.decode_www_form(query).each do |key, value|
        if key.include?("[")
          (grouped[key.partition("[").first] ||= []) << value
        else
          grouped[key] = [value]
        end
      end
      grouped.sort.map do |key, values|
        sorted = values.sort do |a, b|
          DECIMAL.match?(a) && DECIMAL.match?(b) ? a.to_r <=> b.to_r : a <=> b
        end
        "#{escape(key)}=#{escape(sorted.join(","))}"
      end.join("&")
    end

    def signature(method:, path:, query:, body:, timestamp:, nonce:, environment:, secret:)
      text = [method.upcase, path, canonical(query), OpenSSL::Digest::SHA256.hexdigest(body),
              timestamp, nonce, environment].join("\n")
      derived = OpenSSL::Digest::SHA256.hexdigest(secret)
      "sha256=" + OpenSSL::HMAC.hexdigest("SHA256", derived, text)
    end
  end

  module Webhooks
    module_function

    def verify(raw:, headers:, secret:, now: Time.now.to_i, tolerance: 300)
      fields = headers.transform_keys { |k| k.to_s.downcase }
      timestamp = fields["uniexchange-timestamp"].to_s
      event_id = fields["uniexchange-event-id"].to_s
      return false unless fields["uniexchange-signature-version"] == "v1"
      return false if event_id.empty? || secret.to_s.empty? || !raw.is_a?(String)
      return false unless /\A\d{1,12}\z/.match?(timestamp) && (now - timestamp.to_i).abs <= tolerance

      message = "#{timestamp}.#{event_id}.".b + raw.b
      expected = "v1=" + OpenSSL::HMAC.hexdigest("SHA256", secret, message)
      OpenSSL.secure_compare(expected, fields["uniexchange-signature"].to_s)
    end
  end
end
